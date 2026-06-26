python
#!/usr/bin/env python3
"""
Госархив "История России" - Краткая система управления
"""

import os
import json
import hashlib
import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timedelta
import random
import time

# ================================================================
# КОНФИГУРАЦИЯ
# ================================================================

DB_PATH = Path("/tmp/archive.db")
LOG_PATH = Path("/tmp/archive.log")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', 
                   handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler()])
log = logging.getLogger(__name__)

# ================================================================
# БАЗА ДАННЫХ (SQLite)
# ================================================================

def init_db():
    """Инициализация БД"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Таблица документов
    c.execute('''CREATE TABLE IF NOT EXISTS docs (
        id TEXT PRIMARY KEY, title TEXT, year INT, path TEXT, 
        media TEXT, media_id TEXT, checksum TEXT, size INT,
        created TEXT, verified TEXT, corrupted INT DEFAULT 0
    )''')
    
    # Таблица лент
    c.execute('''CREATE TABLE IF NOT EXISTS tapes (
        id TEXT PRIMARY KEY, type TEXT, capacity REAL, used REAL,
        location TEXT, manuf TEXT, next_migrate TEXT, errors INT DEFAULT 0
    )''')
    
    conn.commit()
    conn.close()
    log.info("✅ БД готова")

# ================================================================
# КОНТРОЛЬ ЦЕЛОСТНОСТИ
# ================================================================

def calc_hash(file_path):
    """Рассчитать SHA256"""
    if not Path(file_path).exists():
        return ""
    h = hashlib.sha256()
    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()

def verify_doc(doc_id):
    """Проверить документ"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT path, checksum FROM docs WHERE id=?", (doc_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return False, "Документ не найден"
    
    current = calc_hash(row[0])
    if current == row[1]:
        return True, "OK"
    else:
        return False, f"Хеш не совпадает: {current[:8]}... != {row[1][:8]}..."

def scrub_media(media_path):
    """Проверка читаемости носителя (Scrub)"""
    files = list(Path(media_path).rglob("*")) if Path(media_path).exists() else []
    errors = 0
    for f in files:
        if f.is_file():
            try:
                with open(f, 'rb') as fp:
                    fp.read(4096)
            except:
                errors += 1
    log.info(f"🔍 Scrub: {len(files)} файлов, {errors} ошибок")
    return len(files), errors

# ================================================================
# ПЛАН МИГРАЦИИ (LTO-8 -> LTO-9)
# ================================================================

def get_tapes_to_migrate():
    """Получить ленты для миграции (старше 10 лет)"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM tapes WHERE next_migrate < datetime('now') AND type='LTO-8'")
    tapes = [row[0] for row in c.fetchall()]
    conn.close()
    return tapes

def migrate_tape(tape_id):
    """Миграция ленты на LTO-9"""
    log.info(f"🔄 Миграция {tape_id} -> LTO-9")
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Обновляем документы
    new_tape = f"LTO9_{tape_id.split('_')[1] if '_' in tape_id else '001'}"
    c.execute("UPDATE docs SET media_id=? WHERE media_id=?", (new_tape, tape_id))
    
    # Создаем новую ленту
    c.execute('''INSERT OR REPLACE INTO tapes 
        (id, type, capacity, used, location, manuf, next_migrate)
        VALUES (?, "LTO-9", 18.0, 0, "vault_2", datetime('now'), datetime('now', '+10 years'))
    ''', (new_tape,))
    
    conn.commit()
    conn.close()
    
    log.info(f"✅ Миграция завершена -> {new_tape}")
    return new_tape

# ================================================================
# ВОССТАНОВЛЕНИЕ ДОКУМЕНТА (за 30 минут)
# ================================================================

def restore_doc(doc_id, output_dir="/tmp/restore"):
    """Восстановить документ за < 30 минут"""
    start = time.time()
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT path, media, media_id, checksum FROM docs WHERE id=?", (doc_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return False, "Документ не найден"
    
    # Имитация поиска и копирования
    time.sleep(0.5)
    
    # Проверяем хеш
    if calc_hash(row[0]) != row[3]:
        return False, "Документ поврежден"
    
    # Копируем
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    output = Path(output_dir) / f"{doc_id}_{Path(row[0]).name}"
    Path(row[0]).exists() and open(output, 'w').write("RESTORED")  # Имитация
    
    elapsed = time.time() - start
    log.info(f"✅ Восстановлен {doc_id} за {elapsed:.2f} сек")
    
    if elapsed > 1800:  # 30 минут
        log.warning(f"⚠️ Превышен лимит 30 мин!")
    
    return True, str(output)

# ================================================================
# АУДИТ ЛЕНТ (ежегодный)
# ================================================================

def audit_tape(tape_id, sample_rate=0.05):
    """Проверка читаемости ленты"""
    log.info(f"🔍 Аудит {tape_id}")
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, path, checksum FROM docs WHERE media_id=? ORDER BY RANDOM() LIMIT ?", 
              (tape_id, max(1, int(10 * sample_rate))))
    samples = c.fetchall()
    conn.close()
    
    readable = 0
    for doc_id, path, checksum in samples:
        if Path(path).exists() and calc_hash(path) == checksum:
            readable += 1
    
    result = {
        "tape": tape_id,
        "checked": len(samples),
        "readable": readable,
        "corrupted": len(samples) - readable,
        "status": "OK" if readable == len(samples) else "WARNING"
    }
    
    log.info(f"📊 {tape_id}: {readable}/{len(samples)} читаемы")
    return result

# ================================================================
# ТЕСТОВЫЕ ДАННЫЕ
# ================================================================

def create_test_data():
    """Создать тестовые данные"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Создаем тестовые ленты
    for i in range(5):
        c.execute('''INSERT OR REPLACE INTO tapes 
            (id, type, capacity, used, location, manuf, next_migrate)
            VALUES (?, "LTO-8", 12.0, 8.5, "vault_1", "2016-01-01", "2026-01-01")
        ''', (f"LTO8_{i+1:03d}",))
        
        # Создаем тестовые документы
        for j in range(50):
            doc_id = f"DOC_{i:03d}_{j:04d}"
            c.execute('''INSERT OR REPLACE INTO docs 
                (id, title, year, path, media, media_id, checksum, size, created, verified)
                VALUES (?, ?, ?, ?, "lto", ?, ?, ?, datetime('now'), datetime('now'))
            ''', (doc_id, f"Документ {j}", 1700 + random.randint(0, 320),
                  f"/archive/{doc_id}.pdf", f"LTO8_{i+1:03d}", 
                  hashlib.md5(f"{doc_id}".encode()).hexdigest(), 1024*1024))
    
    conn.commit()
    conn.close()
    log.info("✅ Тестовые данные созданы (5 лент, 250 документов)")

# ================================================================
# ГЛАВНАЯ ФУНКЦИЯ
# ================================================================

def main():
    """Главная функция"""
    print("=" * 60)
    print("🏛️  Госархив 'История России'")
    print("=" * 60)
    
    # 1. Инициализация
    init_db()
    create_test_data()
    
    # 2. Проверка целостности
    doc = "DOC_001_0001"
    ok, msg = verify_doc(doc)
    print(f"📄 Проверка {doc}: {msg}")
    
    # 3. Миграция
    tapes = get_tapes_to_migrate()
    if tapes:
        print(f"🔄 Найдено {len(tapes)} лент для миграции")
        for tape in tapes[:2]:  # Мигрируем только 2 для примера
            migrate_tape(tape)
    
    # 4. Восстановление
    ok, path = restore_doc(doc)
    print(f"📥 Восстановление {doc}: {'✅' if ok else '❌'} {path}")
    
    # 5. Аудит лент
    print("🔍 Аудит лент:")
    for tape in ["LTO8_001", "LTO8_002"]:
        result = audit_tape(tape)
        print(f"  {result['tape']}: {result['readable']}/{result['checked']} читаемы")
    
    # 6. Scrub (проверка читаемости)
    scrub_media("/archive")
    
    print("=" * 60)
    print("✅ Все операции завершены")
    print("=" * 60)

if __name__ == "__main__":
    main()
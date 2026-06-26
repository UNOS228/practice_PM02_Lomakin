import subprocess
import sys
import os
import shutil
import time

def backup_file(file_path):
    """Создает резервную копию файла"""
    backup_path = file_path + ".backup"
    shutil.copy2(file_path, backup_path)
    return backup_path

def restore_file(file_path, backup_path):
    """Восстанавливает файл из резервной копии"""
    shutil.copy2(backup_path, file_path)
    os.remove(backup_path)

def run_all_tests():
    """Запускает все тесты"""
    cmd = [sys.executable, "-m", "pytest", "tests/test_inventory.py", "--tb=no", "--no-header"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return "PASSED" in result.stdout and "FAILED" not in result.stdout

def run_specific_test(test_name):
    """Запускает конкретный тест"""
    cmd = [
        sys.executable, "-m", "pytest",
        f"tests/test_inventory.py::TestInventoryService::{test_name}",
        "--tb=no", "--no-header"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return "PASSED" in result.stdout and "FAILED" not in result.stdout

def apply_mutation(file_path, mutation_func):
    """Применяет мутацию к файлу"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    new_content = mutation_func(content)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

def test_mutation(mutation_name, mutation_func, test_to_check):
    """Тестирует мутацию"""
    print(f"\n{'='*70}")
    print(f"🧬 {mutation_name}")
    print(f"📝 Проверяемый тест: {test_to_check}")
    
    file_path = "src/inventory.py"
    backup = backup_file(file_path)
    
    try:
        # Применяем мутацию
        apply_mutation(file_path, mutation_func)
        
        # Запускаем тест
        passed = run_specific_test(test_to_check)
        
        # Если тест упал (не passed) - мутация убита
        if not passed:
            print("✅ МУТАЦИЯ УБИТА! (тест упал)")
            return True
        else:
            print("❌ МУТАЦИЯ ВЫЖИЛА! (тест прошел)")
            return False
            
    except Exception as e:
        print(f"⚠️ Ошибка: {e}")
        return False
    finally:
        # Восстанавливаем исходный код
        restore_file(file_path, backup)

def main():
    print("="*70)
    print("🧬 РЕАЛЬНОЕ МУТАЦИОННОЕ ТЕСТИРОВАНИЕ")
    print("="*70)
    print("\n⚠️ ВНИМАНИЕ: Скрипт будет изменять файл src/inventory.py")
    print("   Резервная копия будет создана автоматически\n")
    
    # Мутация 1: Убрать проверку дубликата
    def mut1(content):
        return content.replace(
            'if self.is_room_exists(room_number):',
            '# if self.is_room_exists(room_number):'
        )
    
    # Мутация 2: Изменить проверку capacity
    def mut2(content):
        return content.replace(
            'if capacity <= 0:',
            'if capacity < 0:'
        )
    
    # Мутация 3: Изменить проверку price
    def mut3(content):
        return content.replace(
            'if price_per_night <= 0:',
            'if price_per_night < 0:'
        )
    
    # Мутация 4: Убрать деактивацию
    def mut4(content):
        return content.replace(
            'room.is_active = False',
            '# room.is_active = False'
        )
    
    # Мутация 5: Убрать фильтр is_active в get_all_rooms
    def mut5(content):
        return content.replace(
            'if active_only:',
            '# if active_only:'
        )
    
    # Мутация 6: Убрать фильтр is_active в get_rooms_by_type
    def mut6(content):
        return content.replace(
            'and r.is_active',
            '# and r.is_active'
        )
    
    # Мутация 7: Убрать фильтр is_active в get_rooms_by_capacity
    def mut7(content):
        return content.replace(
            'if not r.is_active:\n                continue',
            '# if not r.is_active:\n                # continue'
        )
    
    # Мутация 8: Убрать фильтр is_active в get_total_capacity
    def mut8(content):
        return content.replace(
            'if r.is_active:',
            '# if r.is_active:'
        )
    
    # Мутация 9: Убрать фильтр is_active в get_available_rooms_count
    def mut9(content):
        return content.replace(
            'if r.is_active',
            '# if r.is_active'
        )
    
    # Мутация 10: Убрать фильтр is_active в is_room_exists
    def mut10(content):
        return content.replace(
            'and r.is_active',
            '# and r.is_active'
        )
    
    mutations = [
        ("1. Убрать проверку дубликата номера", mut1, "test_add_room_duplicate_number"),
        ("2. Изменить проверку capacity <= 0", mut2, "test_add_room_invalid_capacity"),
        ("3. Изменить проверку price <= 0", mut3, "test_add_room_invalid_price"),
        ("4. Убрать деактивацию при удалении", mut4, "test_remove_room_success"),
        ("5. Убрать фильтр is_active в get_all_rooms", mut5, "test_get_all_rooms_active_only"),
        ("6. Убрать фильтр is_active в get_rooms_by_type", mut6, "test_get_rooms_by_type_inactive_not_included"),
        ("7. Убрать фильтр is_active в get_rooms_by_capacity", mut7, "test_get_rooms_by_capacity_inactive_not_included"),
        ("8. Убрать фильтр is_active в get_total_capacity", mut8, "test_get_total_capacity_excludes_inactive"),
        ("9. Убрать фильтр is_active в get_available_rooms_count", mut9, "test_get_available_rooms_count_excludes_inactive"),
        ("10. Убрать фильтр is_active в is_room_exists", mut10, "test_is_room_exists_excludes_inactive"),
    ]
    
    results = []
    for mutation_name, mutation_func, test_name in mutations:
        killed = test_mutation(mutation_name, mutation_func, test_name)
        results.append(killed)
        time.sleep(0.5)  # Небольшая пауза между мутациями
    
    # Итоги
    print("\n" + "="*70)
    print("📊 РЕЗУЛЬТАТЫ МУТАЦИОННОГО ТЕСТИРОВАНИЯ")
    print("="*70)
    
    total = len(results)
    killed = sum(1 for r in results if r)
    survived = total - killed
    
    print(f"Всего мутаций: {total}")
    print(f"Убито: {killed} ({killed/total*100:.1f}%)")
    print(f"Выжило: {survived} ({survived/total*100:.1f}%)")
    
    if killed == total:
        print("\n🎉 ВСЕ МУТАЦИИ УБИТЫ! Тесты отличные! ✅")
    else:
        print(f"\n⚠️ {survived} мутаций выжили. Тесты нужно улучшить.")
        print("\n💡 Рекомендации:")
        print("   - Добавьте больше проверок is_active")
        print("   - Убедитесь, что тесты проверяют реальное поведение")
        print("   - Используйте реальные данные, а не моки")
    
    print("\n📋 ДЕТАЛЬНЫЙ ОТЧЕТ:")
    for i, (mutation_name, _, _) in enumerate(mutations, 1):
        status = "✅ УБИТА" if results[i-1] else "❌ ВЫЖИЛА"
        print(f"  {i:2}. {mutation_name[3:55]:<55} → {status}")

if __name__ == "__main__":
    main()

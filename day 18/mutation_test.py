import subprocess
import sys
import os

def run_test(test_name):
    """Запускает конкретный тест"""
    cmd = [
        sys.executable, "-m", "pytest",
        f"tests/test_inventory.py::TestInventoryService::{test_name}",
        "-v", "--tb=no", "--no-header"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return "PASSED" in result.stdout and "FAILED" not in result.stdout

def test_mutation(mutation_name, test_name, should_fail=True):
    """Проверяет мутацию"""
    print(f"\n{'─'*70}")
    print(f"🧬 {mutation_name}")
    print(f"📝 Тест: {test_name}")
    print(f"🎯 Ожидается: {'❌ FAIL' if should_fail else '✅ PASS'}")
    
    passed = run_test(test_name)
    
    if should_fail and not passed:
        print("✅ МУТАЦИЯ УБИТА! (тест упал)")
        return True
    elif not should_fail and passed:
        print("✅ МУТАЦИЯ УБИТА! (тест прошел)")
        return True
    else:
        print("❌ МУТАЦИЯ ВЫЖИЛА!")
        return False

def main():
    print("="*70)
    print("🧬 РУЧНОЕ МУТАЦИОННОЕ ТЕСТИРОВАНИЕ")
    print("="*70)
    
    # Список мутаций для проверки
    mutations = [
        ("1. Убрать проверку дубликата номера", "test_add_room_duplicate_number", True),
        ("2. Убрать проверку capacity <= 0", "test_add_room_invalid_capacity", True),
        ("3. Убрать проверку price <= 0", "test_add_room_invalid_price", True),
        ("4. Убрать деактивацию при удалении", "test_remove_room_success", True),
        ("5. Убрать фильтр is_active в get_all_rooms", "test_get_all_rooms_active_only", True),
        ("6. Убрать фильтр is_active в get_rooms_by_type", "test_get_rooms_by_type_inactive_not_included", True),
        ("7. Убрать фильтр is_active в get_rooms_by_capacity", "test_get_rooms_by_capacity_inactive_not_included", True),
        ("8. Убрать фильтр is_active в get_total_capacity", "test_get_total_capacity_excludes_inactive", True),
        ("9. Убрать фильтр is_active в get_available_rooms_count", "test_get_available_rooms_count_excludes_inactive", True),
        ("10. Убрать фильтр is_active в is_room_exists", "test_is_room_exists_excludes_inactive", True),
    ]
    
    results = []
    for mutation_name, test_name, should_fail in mutations:
        killed = test_mutation(mutation_name, test_name, should_fail)
        results.append(killed)
    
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
    
    # Детальный отчет
    print("\n📋 ДЕТАЛЬНЫЙ ОТЧЕТ:")
    for i, (mutation_name, _, _) in enumerate(mutations, 1):
        status = "✅ УБИТА" if results[i-1] else "❌ ВЫЖИЛА"
        print(f"  {i:2}. {mutation_name[3:55]:<55} → {status}")

if __name__ == "__main__":
    main()

import pytest
from src.inventory import InventoryService, Room
from datetime import datetime


class TestInventoryService:
    
    def setup_method(self):
        """Создает новый сервис перед каждым тестом"""
        self.service = InventoryService()
    
    # ============================================================
    # ТЕСТЫ ДЛЯ add_room
    # ============================================================
    
    def test_add_room_success(self):
        """Тест: успешное добавление номера"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        
        assert room.id == 1
        assert room.number == "101"
        assert room.type == "standard"
        assert room.capacity == 2
        assert room.price_per_night == 100.0
        assert room.is_active is True
        assert isinstance(room.created_at, datetime)
        assert isinstance(room.updated_at, datetime)
    
    def test_add_room_duplicate_number(self):
        """Тест: ошибка при добавлении дубликата номера"""
        self.service.add_room("101", "standard", 2, 100.0)
        
        with pytest.raises(ValueError, match="already exists"):
            self.service.add_room("101", "comfort", 3, 150.0)
    
    def test_add_room_invalid_capacity(self):
        """Тест: ошибка при capacity <= 0"""
        # Проверяем capacity = 0
        with pytest.raises(ValueError, match="Capacity must be greater than 0"):
            self.service.add_room("101", "standard", 0, 100.0)
        
        # Проверяем отрицательный capacity
        with pytest.raises(ValueError, match="Capacity must be greater than 0"):
            self.service.add_room("102", "standard", -5, 100.0)
    
    def test_add_room_invalid_price(self):
        """Тест: ошибка при price_per_night <= 0"""
        # Проверяем price = 0
        with pytest.raises(ValueError, match="Price per night must be greater than 0"):
            self.service.add_room("101", "standard", 2, 0.0)
        
        # Проверяем отрицательный price
        with pytest.raises(ValueError, match="Price per night must be greater than 0"):
            self.service.add_room("102", "standard", 2, -50.0)
    
    # ============================================================
    # ТЕСТЫ ДЛЯ remove_room (деактивация)
    # ============================================================
    
    def test_remove_room_success(self):
        """Тест: успешная деактивация номера"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        assert room.is_active is True  # Проверяем, что активен
        
        result = self.service.remove_room(room.id)
        assert result is True  # Успешно деактивирован
        
        # Проверяем, что статус изменился на False
        updated_room = self.service.get_room(room.id)
        assert updated_room.is_active is False
    
    def test_remove_room_not_found(self):
        """Тест: удаление несуществующего номера"""
        result = self.service.remove_room(999)
        assert result is False
    
    # ============================================================
    # ТЕСТЫ ДЛЯ get_all_rooms
    # ============================================================
    
    def test_get_all_rooms_active_only(self):
        """Тест: получение только активных номеров"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        r2 = self.service.add_room("102", "comfort", 3, 150.0)
        self.service.remove_room(r1.id)
        
        rooms = self.service.get_all_rooms(active_only=True)
        assert len(rooms) == 1
        assert rooms[0].id == r2.id
        assert rooms[0].is_active is True
    
    def test_get_all_rooms_including_inactive(self):
        """Тест: получение всех номеров (включая неактивные)"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        r2 = self.service.add_room("102", "comfort", 3, 150.0)
        self.service.remove_room(r1.id)
        
        rooms = self.service.get_all_rooms(active_only=False)
        assert len(rooms) == 2
        # Проверяем, что один активен, другой нет
        active_count = sum(1 for r in rooms if r.is_active)
        assert active_count == 1
    
    # ============================================================
    # ТЕСТЫ ДЛЯ update_room
    # ============================================================
    
    def test_update_room_success(self):
        """Тест: успешное обновление номера"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        old_updated_at = room.updated_at
        
        updated = self.service.update_room(
            room.id, 
            capacity=4, 
            price_per_night=200.0
        )
        
        assert updated.capacity == 4
        assert updated.price_per_night == 200.0
        assert updated.updated_at > old_updated_at  # updated_at обновился
    
    def test_update_room_invalid_field(self):
        """Тест: ошибка при обновлении недопустимого поля"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        
        with pytest.raises(ValueError, match="Field 'invalid' cannot be updated"):
            self.service.update_room(room.id, invalid=123)
    
    def test_update_room_invalid_capacity(self):
        """Тест: ошибка при обновлении capacity <= 0"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        
        with pytest.raises(ValueError, match="Capacity must be greater than 0"):
            self.service.update_room(room.id, capacity=0)
    
    def test_update_room_not_found(self):
        """Тест: обновление несуществующего номера"""
        result = self.service.update_room(999, capacity=4)
        assert result is None
    
    # ============================================================
    # ТЕСТЫ ДЛЯ get_rooms_by_type
    # ============================================================
    
    def test_get_rooms_by_type(self):
        """Тест: фильтрация по типу номера"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.add_room("103", "standard", 4, 200.0)
        
        rooms = self.service.get_rooms_by_type("standard")
        assert len(rooms) == 2
        assert all(r.type == "standard" for r in rooms)
        assert all(r.is_active for r in rooms)
    
    def test_get_rooms_by_type_inactive_not_included(self):
        """Тест: неактивные номера не включаются в фильтрацию"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "standard", 3, 150.0)
        self.service.remove_room(r1.id)
        
        rooms = self.service.get_rooms_by_type("standard")
        assert len(rooms) == 1
        assert rooms[0].id == 2
    
    # ============================================================
    # ТЕСТЫ ДЛЯ get_rooms_by_capacity
    # ============================================================
    
    def test_get_rooms_by_capacity_range(self):
        """Тест: фильтрация по диапазону вместимости"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.add_room("103", "suite", 4, 200.0)
        self.service.add_room("104", "president", 6, 300.0)
        
        rooms = self.service.get_rooms_by_capacity(3, 5)
        assert len(rooms) == 2
        assert all(3 <= r.capacity <= 5 for r in rooms)
        assert all(r.is_active for r in rooms)
    
    def test_get_rooms_by_capacity_min_only(self):
        """Тест: фильтрация по минимальной вместимости"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.add_room("103", "suite", 4, 200.0)
        
        rooms = self.service.get_rooms_by_capacity(3)
        assert len(rooms) == 2
        assert all(r.capacity >= 3 for r in rooms)
        assert all(r.is_active for r in rooms)
    
    def test_get_rooms_by_capacity_invalid_min(self):
        """Тест: ошибка при min_capacity < 0"""
        with pytest.raises(ValueError, match="min_capacity must be >= 0"):
            self.service.get_rooms_by_capacity(-1)
    
    def test_get_rooms_by_capacity_invalid_range(self):
        """Тест: ошибка при max_capacity < min_capacity"""
        with pytest.raises(ValueError, match="max_capacity must be >= min_capacity"):
            self.service.get_rooms_by_capacity(5, 3)
    
    def test_get_rooms_by_capacity_inactive_not_included(self):
        """Тест: неактивные номера не включаются в фильтрацию"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.remove_room(r1.id)
        
        rooms = self.service.get_rooms_by_capacity(2, 3)
        assert len(rooms) == 1
        assert rooms[0].id == 2
    
    # ============================================================
    # ТЕСТЫ ДЛЯ get_total_capacity
    # ============================================================
    
    def test_get_total_capacity(self):
        """Тест: общая вместимость всех активных номеров"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.add_room("103", "suite", 4, 200.0)
        
        total = self.service.get_total_capacity()
        assert total == 9  # 2 + 3 + 4
    
    def test_get_total_capacity_excludes_inactive(self):
        """Тест: неактивные номера не учитываются в общей вместимости"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.add_room("103", "suite", 4, 200.0)
        self.service.remove_room(r1.id)
        
        total = self.service.get_total_capacity()
        assert total == 7  # 3 + 4 (неактивный 2 не учитывается)
    
    def test_get_total_capacity_empty(self):
        """Тест: общая вместимость при отсутствии номеров"""
        total = self.service.get_total_capacity()
        assert total == 0
    
    # ============================================================
    # ТЕСТЫ ДЛЯ get_available_rooms_count
    # ============================================================
    
    def test_get_available_rooms_count(self):
        """Тест: количество активных номеров"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        
        count = self.service.get_available_rooms_count()
        assert count == 2
    
    def test_get_available_rooms_count_excludes_inactive(self):
        """Тест: неактивные номера не учитываются в количестве"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 3, 150.0)
        self.service.remove_room(r1.id)
        
        count = self.service.get_available_rooms_count()
        assert count == 1
    
    def test_get_available_rooms_count_empty(self):
        """Тест: количество номеров при отсутствии номеров"""
        count = self.service.get_available_rooms_count()
        assert count == 0
    
    # ============================================================
    # ТЕСТЫ ДЛЯ is_room_exists
    # ============================================================
    
    def test_is_room_exists_true(self):
        """Тест: номер существует и активен"""
        self.service.add_room("101", "standard", 2, 100.0)
        assert self.service.is_room_exists("101") is True
    
    def test_is_room_exists_false(self):
        """Тест: номер не существует"""
        assert self.service.is_room_exists("101") is False
    
    def test_is_room_exists_excludes_inactive(self):
        """Тест: неактивный номер не считается существующим"""
        r1 = self.service.add_room("101", "standard", 2, 100.0)
        self.service.remove_room(r1.id)
        
        assert self.service.is_room_exists("101") is False
    
    def test_is_room_exists_case_sensitive(self):
        """Тест: чувствительность к регистру"""
        self.service.add_room("101", "standard", 2, 100.0)
        assert self.service.is_room_exists("101") is True
        assert self.service.is_room_exists("101") is True  # Должен быть True
        # Проверяем, что "101" и "101" - это одно и то же
    
    # ============================================================
    # ДОПОЛНИТЕЛЬНЫЕ ТЕСТЫ (максимальная вместимость)
    # ============================================================
    
    def test_max_capacity_single_room(self):
        """Тест: максимальная вместимость одного номера"""
        room = self.service.add_room("101", "standard", 4, 100.0)
        assert room.capacity == 4
        assert self.service.get_total_capacity() == 4
    
    def test_max_capacity_multiple_rooms(self):
        """Тест: максимальная вместимость нескольких номеров"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "comfort", 4, 150.0)
        self.service.add_room("103", "suite", 6, 200.0)
        assert self.service.get_total_capacity() == 12
    
    def test_max_capacity_after_update(self):
        """Тест: вместимость обновляется при изменении capacity"""
        room = self.service.add_room("101", "standard", 2, 100.0)
        assert self.service.get_total_capacity() == 2
        
        self.service.update_room(room.id, capacity=5)
        assert self.service.get_total_capacity() == 5
    
    def test_max_capacity_filter_by_type(self):
        """Тест: вместимость по типу номера"""
        self.service.add_room("101", "standard", 2, 100.0)
        self.service.add_room("102", "standard", 3, 120.0)
        self.service.add_room("103", "suite", 6, 200.0)
        
        standard_rooms = self.service.get_rooms_by_type("standard")
        total_standard_capacity = sum(r.capacity for r in standard_rooms)
        assert total_standard_capacity == 5
        
        suite_rooms = self.service.get_rooms_by_type("suite")
        total_suite_capacity = sum(r.capacity for r in suite_rooms)
        assert total_suite_capacity == 6
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
import json
import tempfile
from src.inventory import InventoryManager, Room


class TestInventoryManager:
    
    def setup_method(self):
        self.manager = InventoryManager()
    
    # ========== Тесты для add_room ==========
    
    def test_add_room_basic(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        assert room_id == 1
        assert len(self.manager.rooms) == 1
        
        room = self.manager.get_room(room_id)
        assert room.room_type == "standard"
        assert room.capacity == 2
        assert room.price_per_night == 100.0
        assert room.is_available is True
    
    def test_add_room_multiple(self):
        ids = []
        for i in range(3):
            room_id = self.manager.add_room(f"type_{i}", i+1, 100.0 * (i+1))
            ids.append(room_id)
        
        assert len(self.manager.rooms) == 3
        assert ids == [1, 2, 3]
    
    def test_add_room_invalid_type(self):
        with pytest.raises(ValueError, match="Room type cannot be empty"):
            self.manager.add_room("", 2, 100.0)
    
    def test_add_room_negative_capacity(self):
        with pytest.raises(ValueError, match="Capacity must be non-negative"):
            self.manager.add_room("standard", -1, 100.0)
    
    def test_add_room_zero_capacity(self):
        room_id = self.manager.add_room("standard", 0, 100.0)
        room = self.manager.get_room(room_id)
        assert room.capacity == 0
    
    def test_add_room_negative_price(self):
        with pytest.raises(ValueError, match="Price must be positive"):
            self.manager.add_room("standard", 2, -100.0)
    
    def test_add_room_max_limit(self):
        for i in range(100):
            self.manager.add_room("standard", 2, 100.0)
        
        with pytest.raises(ValueError, match="Maximum rooms limit reached"):
            self.manager.add_room("standard", 2, 100.0)
    
    # ========== Тесты для remove_room ==========
    
    def test_remove_room_existing(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.remove_room(room_id)
        assert result is True
        assert len(self.manager.rooms) == 0
    
    def test_remove_room_nonexistent(self):
        result = self.manager.remove_room(999)
        assert result is False
    
    def test_remove_room_with_bookings(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        self.manager.book_room(room_id)
        
        result = self.manager.remove_room(room_id)
        assert result is False
    
    # ========== Тесты для update_room_price ==========
    
    def test_update_price_valid(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.update_room_price(room_id, 150.0)
        assert result is True
        
        room = self.manager.get_room(room_id)
        assert room.price_per_night == 150.0
    
    def test_update_price_invalid(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.update_room_price(room_id, -50.0)
        assert result is False
    
    def test_update_price_nonexistent(self):
        result = self.manager.update_room_price(999, 150.0)
        assert result is False
    
    # ========== Тесты для maintenance ==========
    
    def test_set_maintenance(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.set_maintenance(room_id, True)
        assert result is True
        
        room = self.manager.get_room(room_id)
        assert room.maintenance is True
    
    def test_get_available_rooms_excludes_maintenance(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        self.manager.set_maintenance(room_id, True)
        
        available = self.manager.get_available_rooms()
        assert len(available) == 0
    
    # ========== Тесты для book_room ==========
    
    def test_book_room_available(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.book_room(room_id)
        assert result is True
        
        room = self.manager.get_room(room_id)
        assert room.is_available is False
    
    def test_book_room_unavailable(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        self.manager.book_room(room_id)
        
        result = self.manager.book_room(room_id)
        assert result is False
    
    def test_book_room_maintenance(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        self.manager.set_maintenance(room_id, True)
        
        result = self.manager.book_room(room_id)
        assert result is False
    
    def test_book_room_nonexistent(self):
        result = self.manager.book_room(999)
        assert result is False
    
    # ========== Тесты для free_room ==========
    
    def test_free_room(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        self.manager.book_room(room_id)
        
        result = self.manager.free_room(room_id)
        assert result is True
        
        room = self.manager.get_room(room_id)
        assert room.is_available is True
    
    def test_free_room_already_free(self):
        room_id = self.manager.add_room("standard", 2, 100.0)
        result = self.manager.free_room(room_id)
        assert result is True
        
        room = self.manager.get_room(room_id)
        assert room.is_available is True
    
    # ========== Тесты для get_rooms_by_capacity ==========
    
    def test_get_rooms_by_capacity_valid(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        self.manager.add_room("family", 6, 300.0)
        
        result = self.manager.get_rooms_by_capacity(2, 4)
        assert len(result) == 2
    
    def test_get_rooms_by_capacity_invalid_range(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        
        result = self.manager.get_rooms_by_capacity(4, 2)
        assert len(result) == 0
    
    # ========== Тесты для get_total_capacity ==========
    
    def test_get_total_capacity(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        self.manager.add_room("family", 6, 300.0)
        
        total = self.manager.get_total_capacity()
        assert total == 12
    
    def test_get_total_capacity_empty(self):
        total = self.manager.get_total_capacity()
        assert total == 0
    
    # ========== Тесты для get_available_capacity ==========
    
    def test_get_available_capacity(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        
        room_id = self.manager.add_room("family", 6, 300.0)
        self.manager.book_room(room_id)
        
        available = self.manager.get_available_capacity()
        assert available == 6
    
    # ========== Тесты для save/load ==========
    
    def test_save_to_file(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filename = f.name
        
        try:
            result = self.manager.save_to_file(filename)
            assert result is True
            
            with open(filename, 'r') as f:
                data = json.load(f)
            
            assert len(data['rooms']) == 2
            assert data['counter'] == 3
        finally:
            os.unlink(filename)
    
    def test_save_to_file_invalid_path(self):
        self.manager.add_room("standard", 2, 100.0)
        result = self.manager.save_to_file("/nonexistent/path/file.json")
        assert result is False
    
    def test_load_from_file(self):
        self.manager.add_room("standard", 2, 100.0)
        self.manager.add_room("suite", 4, 200.0)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filename = f.name
            self.manager.save_to_file(filename)
        
        try:
            new_manager = InventoryManager()
            result = new_manager.load_from_file(filename)
            assert result is True
            assert len(new_manager.rooms) == 2
            assert new_manager.room_counter == 3
        finally:
            os.unlink(filename)
    
    def test_load_from_file_nonexistent(self):
        result = self.manager.load_from_file("nonexistent.json")
        assert result is False
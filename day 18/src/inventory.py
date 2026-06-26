from typing import List, Dict, Optional
from datetime import datetime


class Room:
    """Модель номера"""
    def __init__(self, room_id: int, room_number: str, room_type: str, 
                 capacity: int, price_per_night: float, is_active: bool = True):
        self.id = room_id
        self.number = room_number
        self.type = room_type
        self.capacity = capacity
        self.price_per_night = price_per_night
        self.is_active = is_active
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
    
    def __repr__(self):
        return f"Room({self.number}, {self.type}, capacity={self.capacity})"


class InventoryService:
    """Сервис управления номерным фондом"""
    
    def __init__(self):
        self._rooms: Dict[int, Room] = {}
        self._next_id = 1
    
    def add_room(self, room_number: str, room_type: str, capacity: int, 
                 price_per_night: float) -> Room:
        """Добавить новый номер"""
        # ИСПРАВЛЕНО: проверка на дубликат
        if self.is_room_exists(room_number):
            raise ValueError(f"Room with number {room_number} already exists")
        
        # ИСПРАВЛЕНО: проверка capacity > 0
        if capacity <= 0:
            raise ValueError("Capacity must be greater than 0")
        
        # ИСПРАВЛЕНО: проверка price_per_night > 0
        if price_per_night <= 0:
            raise ValueError("Price per night must be greater than 0")
        
        room = Room(
            room_id=self._next_id,
            room_number=room_number,
            room_type=room_type,
            capacity=capacity,
            price_per_night=price_per_night
        )
        self._rooms[self._next_id] = room
        self._next_id += 1
        return room
    
    def remove_room(self, room_id: int) -> bool:
        """Деактивировать номер"""
        # ИСПРАВЛЕНО: деактивация вместо удаления
        room = self._rooms.get(room_id)
        if not room:
            return False
        room.is_active = False
        room.updated_at = datetime.now()
        return True
    
    def get_room(self, room_id: int) -> Optional[Room]:
        """Получить номер по ID"""
        return self._rooms.get(room_id)
    
    def get_all_rooms(self, active_only: bool = True) -> List[Room]:
        """Получить все номера"""
        rooms = list(self._rooms.values())
        if active_only:
            rooms = [r for r in rooms if r.is_active]
        return rooms
    
    def update_room(self, room_id: int, **kwargs) -> Optional[Room]:
        """Обновить данные номера"""
        room = self._rooms.get(room_id)
        if not room:
            return None
        
        # ИСПРАВЛЕНО: разрешенные для обновления поля
        allowed_fields = {'room_number', 'room_type', 'capacity', 'price_per_night'}
        
        for key, value in kwargs.items():
            if key not in allowed_fields:
                raise ValueError(f"Field '{key}' cannot be updated")
            
            # ИСПРАВЛЕНО: валидация значений
            if key == 'capacity' and value <= 0:
                raise ValueError("Capacity must be greater than 0")
            if key == 'price_per_night' and value <= 0:
                raise ValueError("Price per night must be greater than 0")
            if key == 'room_number' and self.is_room_exists(value):
                existing = self._get_room_by_number(value)
                if existing and existing.id != room_id:
                    raise ValueError(f"Room with number {value} already exists")
            
            setattr(room, key, value)
        
        # ИСПРАВЛЕНО: обновление updated_at
        room.updated_at = datetime.now()
        return room
    
    def _get_room_by_number(self, room_number: str) -> Optional[Room]:
        """Вспомогательный метод: поиск номера по номеру"""
        for r in self._rooms.values():
            if r.number == room_number:
                return r
        return None
    
    def get_rooms_by_type(self, room_type: str) -> List[Room]:
        """Получить активные номера по типу"""
        # ИСПРАВЛЕНО: учитываем is_active
        return [r for r in self._rooms.values() if r.type == room_type and r.is_active]
    
    def get_rooms_by_capacity(self, min_capacity: int, max_capacity: Optional[int] = None) -> List[Room]:
        """Получить активные номера по вместимости"""
        # ИСПРАВЛЕНО: проверка min_capacity
        if min_capacity < 0:
            raise ValueError("min_capacity must be >= 0")
        
        if max_capacity is not None and max_capacity < min_capacity:
            raise ValueError("max_capacity must be >= min_capacity")
        
        # ИСПРАВЛЕНО: учитываем is_active
        result = []
        for r in self._rooms.values():
            if not r.is_active:
                continue
            if r.capacity >= min_capacity:
                if max_capacity is None or r.capacity <= max_capacity:
                    result.append(r)
        return result
    
    def get_total_capacity(self) -> int:
        """Получить общую вместимость всех активных номеров"""
        # ИСПРАВЛЕНО: суммируем только активные
        total = 0
        for r in self._rooms.values():
            if r.is_active:
                total += r.capacity
        return total
    
    def get_available_rooms_count(self) -> int:
        """Получить количество активных номеров"""
        # ИСПРАВЛЕНО: считаем только активные
        return sum(1 for r in self._rooms.values() if r.is_active)
    
    def is_room_exists(self, room_number: str) -> bool:
        """Проверить существование активного номера"""
        # ИСПРАВЛЕНО: учитываем is_active
        for r in self._rooms.values():
            if r.number == room_number and r.is_active:
                return True
        return False
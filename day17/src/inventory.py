from typing import List, Dict, Optional
import json
import os


class Room:
    def __init__(self, room_id: int, room_type: str, capacity: int, price_per_night: float):
        self.id = room_id
        self.room_type = room_type
        self.capacity = capacity
        self.price_per_night = price_per_night
        self.is_available = True
        self.maintenance = False
        self.bookings = []


class InventoryManager:
    def __init__(self):
        self.rooms: Dict[int, Room] = {}
        self.room_counter = 1
        self.max_rooms = 100

    def add_room(self, room_type: str, capacity: int, price_per_night: float) -> int:
        if not room_type:
            raise ValueError("Room type cannot be empty")
        if capacity < 0:
            raise ValueError("Capacity must be non-negative")
        if price_per_night <= 0:
            raise ValueError("Price must be positive")
        if len(self.rooms) >= self.max_rooms:
            raise ValueError("Maximum rooms limit reached")

        room = Room(self.room_counter, room_type, capacity, price_per_night)
        self.rooms[self.room_counter] = room
        self.room_counter += 1
        return room.id

    def remove_room(self, room_id: int) -> bool:
        room = self.get_room(room_id)
        if not room:
            return False
        if not room.is_available:
            return False
        del self.rooms[room_id]
        return True

    def get_room(self, room_id: int) -> Optional[Room]:
        return self.rooms.get(room_id)

    def update_room_price(self, room_id: int, new_price: float) -> bool:
        room = self.get_room(room_id)
        if not room:
            return False
        if new_price <= 0:
            return False
        room.price_per_night = new_price
        return True

    def set_maintenance(self, room_id: int, maintenance: bool) -> bool:
        room = self.get_room(room_id)
        if not room:
            return False
        if maintenance and not room.is_available:
            raise ValueError("Cannot set maintenance for booked room")
        room.maintenance = maintenance
        return True

    def get_available_rooms(self) -> List[Room]:
        return [
            room for room in self.rooms.values()
            if room.is_available and not room.maintenance
        ]

    def get_rooms_by_type(self, room_type: str) -> List[Room]:
        result = []
        for room in self.rooms.values():
            if room.room_type.lower() == room_type.lower():
                result.append(room)
        return result

    def get_rooms_by_capacity(self, min_capacity: int, max_capacity: int) -> List[Room]:
        if min_capacity > max_capacity:
            return []
        result = []
        for room in self.rooms.values():
            if min_capacity <= room.capacity <= max_capacity:
                result.append(room)
        return result

    def book_room(self, room_id: int) -> bool:
        room = self.get_room(room_id)
        if not room:
            return False
        if not room.is_available or room.maintenance:
            return False
        room.is_available = False
        return True

    def free_room(self, room_id: int) -> bool:
        room = self.get_room(room_id)
        if not room:
            return False
        room.is_available = True
        return True

    def get_total_capacity(self) -> int:
        return sum(room.capacity for room in self.rooms.values())

    def get_available_capacity(self) -> int:
        return sum(
            room.capacity for room in self.rooms.values()
            if room.is_available and not room.maintenance
        )

    def save_to_file(self, filename: str) -> bool:
        try:
            data = {
                'rooms': [
                    {
                        'id': r.id,
                        'type': r.room_type,
                        'capacity': r.capacity,
                        'price': r.price_per_night,
                        'available': r.is_available,
                        'maintenance': r.maintenance
                    }
                    for r in self.rooms.values()
                ],
                'counter': self.room_counter
            }
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            return True
        except Exception:
            return False

    def load_from_file(self, filename: str) -> bool:
        try:
            with open(filename, 'r') as f:
                data = json.load(f)

            self.rooms = {}
            self.room_counter = data['counter']

            for room_data in data['rooms']:
                room = Room(
                    room_data['id'],
                    room_data['type'],
                    room_data['capacity'],
                    room_data['price']
                )
                room.is_available = room_data['available']
                room.maintenance = room_data['maintenance']
                self.rooms[room.id] = room

            return True
        except Exception:
            return False
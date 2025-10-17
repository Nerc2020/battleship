#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Морской бой (Battleship) - игра против компьютера
Автор: Sergey Kovalenko
"""

import tkinter as tk
from tkinter import messagebox, ttk
import random
from enum import Enum
from typing import List, Tuple, Optional

class CellState(Enum):
    EMPTY = 0
    SHIP = 1
    HIT = 2
    MISS = 3

class Ship:
    def __init__(self, length: int, row: int, col: int, is_horizontal: bool):
        self.length = length
        self.row = row
        self.col = col
        self.is_horizontal = is_horizontal
        self.hits = 0
    
    def is_sunk(self) -> bool:
        return self.hits >= self.length
    
    def get_coordinates(self) -> List[Tuple[int, int]]:
        coords = []
        for i in range(self.length):
            if self.is_horizontal:
                coords.append((self.row, self.col + i))
            else:
                coords.append((self.row + i, self.col))
        return coords

class GameBoard:
    def __init__(self, size: int = 10):
        self.size = size
        self.grid = [[CellState.EMPTY for _ in range(size)] for _ in range(size)]
        self.ships = []
        self.shots_taken = []
    
    def can_place_ship(self, ship: Ship) -> bool:
        coords = ship.get_coordinates()
        
        # Проверяем границы поля
        for row, col in coords:
            if row < 0 or row >= self.size or col < 0 or col >= self.size:
                return False
        
        # Проверяем столкновения с другими кораблями (включая диагонали)
        for row, col in coords:
            for dr in [-1, 0, 1]:
                for dc in [-1, 0, 1]:
                    nr, nc = row + dr, col + dc
                    if 0 <= nr < self.size and 0 <= nc < self.size:
                        if self.grid[nr][nc] == CellState.SHIP:
                            return False
        
        return True
    
    def place_ship(self, ship: Ship) -> bool:
        if not self.can_place_ship(ship):
            return False
        
        coords = ship.get_coordinates()
        for row, col in coords:
            self.grid[row][col] = CellState.SHIP
        
        self.ships.append(ship)
        return True
    
    def place_ships_randomly(self):
        # Размеры кораблей: 1x4, 2x3, 3x2, 4x1
        ship_sizes = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
        
        for size in ship_sizes:
            placed = False
            attempts = 0
            while not placed and attempts < 100:
                row = random.randint(0, self.size - 1)
                col = random.randint(0, self.size - 1)
                is_horizontal = random.choice([True, False])
                
                ship = Ship(size, row, col, is_horizontal)
                if self.place_ship(ship):
                    placed = True
                attempts += 1
    
    def shoot(self, row: int, col: int) -> Tuple[bool, bool]:
        """
        Стреляет в указанную клетку
        Возвращает: (попадание, корабль потоплен)
        """
        if (row, col) in self.shots_taken:
            return False, False
        
        self.shots_taken.append((row, col))
        
        if self.grid[row][col] == CellState.SHIP:
            self.grid[row][col] = CellState.HIT
            
            # Найти корабль и увеличить счетчик попаданий
            for ship in self.ships:
                if (row, col) in ship.get_coordinates():
                    ship.hits += 1
                    return True, ship.is_sunk()
            
            return True, False
        else:
            self.grid[row][col] = CellState.MISS
            return False, False
    
    def all_ships_sunk(self) -> bool:
        return all(ship.is_sunk() for ship in self.ships)

class ComputerAI:
    def __init__(self, board_size: int = 10):
        self.board_size = board_size
        self.target_queue = []
        self.hit_cells = []
        self.last_hit = None
        self.hunt_mode = False
    
    def get_next_shot(self, shots_taken: List[Tuple[int, int]]) -> Tuple[int, int]:
        # Если есть цели в очереди, стреляем по ним
        if self.target_queue:
            return self.target_queue.pop(0)
        
        # Если мы в режиме охоты (после попадания)
        if self.hunt_mode and self.last_hit:
            row, col = self.last_hit
            directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
            
            for dr, dc in directions:
                new_row, new_col = row + dr, col + dc
                if (0 <= new_row < self.board_size and 
                    0 <= new_col < self.board_size and 
                    (new_row, new_col) not in shots_taken):
                    return new_row, new_col
        
        # Случайная стрельба по шахматному принципу
        valid_shots = []
        for row in range(self.board_size):
            for col in range(self.board_size):
                if ((row + col) % 2 == 0 and 
                    (row, col) not in shots_taken):
                    valid_shots.append((row, col))
        
        if valid_shots:
            return random.choice(valid_shots)
        
        # Если шахматные клетки закончились, стреляем по любым
        for row in range(self.board_size):
            for col in range(self.board_size):
                if (row, col) not in shots_taken:
                    return row, col
        
        return 0, 0  # Не должно произойти
    
    def register_hit(self, row: int, col: int, ship_sunk: bool):
        self.hit_cells.append((row, col))
        self.last_hit = (row, col)
        self.hunt_mode = True
        
        if not ship_sunk:
            # Добавляем соседние клетки в очередь целей
            directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
            for dr, dc in directions:
                new_row, new_col = row + dr, col + dc
                if (0 <= new_row < self.board_size and 
                    0 <= new_col < self.board_size):
                    self.target_queue.append((new_row, new_col))
        else:
            # Корабль потоплен, выходим из режима охоты
            self.hunt_mode = False
            self.target_queue.clear()
    
    def register_miss(self, row: int, col: int):
        if (row, col) in self.target_queue:
            self.target_queue.remove((row, col))

class BattleshipGame:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Морской бой - Battleship")
        self.root.geometry("800x600")
        
        self.player_board = GameBoard()
        self.computer_board = GameBoard()
        self.ai = ComputerAI()
        
        self.game_state = "setup"  # setup, playing, finished
        self.player_turn = True
        
        self.setup_ui()
        self.computer_board.place_ships_randomly()
    
    def setup_ui(self):
        # Главное меню
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Заголовок
        title_label = ttk.Label(self.main_frame, text="МОРСКОЙ БОЙ", 
                               font=("Arial", 16, "bold"))
        title_label.pack(pady=10)
        
        # Кнопки управления
        control_frame = ttk.Frame(self.main_frame)
        control_frame.pack(pady=10)
        
        self.setup_button = ttk.Button(control_frame, text="Расставить корабли автоматически", 
                                      command=self.auto_setup_ships)
        self.setup_button.pack(side=tk.LEFT, padx=5)
        
        self.start_button = ttk.Button(control_frame, text="Начать игру", 
                                      command=self.start_game, state=tk.DISABLED)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.new_game_button = ttk.Button(control_frame, text="Новая игра", 
                                         command=self.new_game)
        self.new_game_button.pack(side=tk.LEFT, padx=5)
        
        # Игровые поля
        self.game_frame = ttk.Frame(self.main_frame)
        self.game_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Поле игрока
        player_frame = ttk.LabelFrame(self.game_frame, text="Ваше поле")
        player_frame.pack(side=tk.LEFT, padx=10, fill=tk.BOTH, expand=True)
        
        self.player_buttons = []
        for i in range(10):
            row = []
            for j in range(10):
                btn = tk.Button(player_frame, width=3, height=1, 
                               font=("Arial", 8), state=tk.DISABLED)
                btn.grid(row=i, column=j, padx=1, pady=1)
                row.append(btn)
            self.player_buttons.append(row)
        
        # Поле компьютера
        computer_frame = ttk.LabelFrame(self.game_frame, text="Поле противника")
        computer_frame.pack(side=tk.RIGHT, padx=10, fill=tk.BOTH, expand=True)
        
        self.computer_buttons = []
        for i in range(10):
            row = []
            for j in range(10):
                btn = tk.Button(computer_frame, width=3, height=1, 
                               font=("Arial", 8), state=tk.DISABLED,
                               command=lambda r=i, c=j: self.player_shoot(r, c))
                btn.grid(row=i, column=j, padx=1, pady=1)
                row.append(btn)
            self.computer_buttons.append(row)
        
        # Статус игры
        self.status_label = ttk.Label(self.main_frame, 
                                     text="Нажмите 'Расставить корабли автоматически' для начала",
                                     font=("Arial", 12))
        self.status_label.pack(pady=10)
    
    def auto_setup_ships(self):
        self.player_board = GameBoard()
        self.player_board.place_ships_randomly()
        self.update_player_board_display()
        self.setup_button.config(state=tk.DISABLED)
        self.start_button.config(state=tk.NORMAL)
        self.status_label.config(text="Корабли расставлены! Нажмите 'Начать игру'")
    
    def start_game(self):
        self.game_state = "playing"
        self.start_button.config(state=tk.DISABLED)
        
        # Включаем кнопки поля противника
        for i in range(10):
            for j in range(10):
                self.computer_buttons[i][j].config(state=tk.NORMAL)
        
        self.status_label.config(text="Игра началась! Ваш ход - стреляйте по полю противника")
    
    def player_shoot(self, row: int, col: int):
        if self.game_state != "playing" or not self.player_turn:
            return
        
        hit, ship_sunk = self.computer_board.shoot(row, col)
        self.update_computer_board_display()
        
        if hit:
            if ship_sunk:
                self.status_label.config(text="Попадание! Корабль потоплен! Стреляйте еще раз!")
            else:
                self.status_label.config(text="Попадание! Стреляйте еще раз!")
            
            if self.computer_board.all_ships_sunk():
                self.end_game("Поздравляем! Вы выиграли!")
                return
        else:
            self.status_label.config(text="Промах! Ход компьютера...")
            self.player_turn = False
            self.root.after(1000, self.computer_turn)
    
    def computer_turn(self):
        if self.game_state != "playing" or self.player_turn:
            return
        
        row, col = self.ai.get_next_shot(self.player_board.shots_taken)
        hit, ship_sunk = self.player_board.shoot(row, col)
        
        if hit:
            self.ai.register_hit(row, col, ship_sunk)
            if ship_sunk:
                self.status_label.config(text="Компьютер попал и потопил ваш корабль!")
            else:
                self.status_label.config(text="Компьютер попал в ваш корабль!")
            
            if self.player_board.all_ships_sunk():
                self.end_game("Компьютер выиграл! Попробуйте еще раз!")
                return
            
            # Компьютер стреляет еще раз
            self.root.after(1500, self.computer_turn)
        else:
            self.ai.register_miss(row, col)
            self.status_label.config(text="Компьютер промахнулся! Ваш ход!")
            self.player_turn = True
        
        self.update_player_board_display()
    
    def update_player_board_display(self):
        for i in range(10):
            for j in range(10):
                cell_state = self.player_board.grid[i][j]
                btn = self.player_buttons[i][j]
                
                if cell_state == CellState.SHIP:
                    btn.config(bg="blue", text="■")
                elif cell_state == CellState.HIT:
                    btn.config(bg="red", text="X")
                elif cell_state == CellState.MISS:
                    btn.config(bg="lightblue", text="•")
                else:
                    btn.config(bg="lightgray", text="")
    
    def update_computer_board_display(self):
        for i in range(10):
            for j in range(10):
                cell_state = self.computer_board.grid[i][j]
                btn = self.computer_buttons[i][j]
                
                if cell_state == CellState.HIT:
                    btn.config(bg="red", text="X", state=tk.DISABLED)
                elif cell_state == CellState.MISS:
                    btn.config(bg="lightblue", text="•", state=tk.DISABLED)
                elif (i, j) in self.computer_board.shots_taken:
                    btn.config(state=tk.DISABLED)
    
    def end_game(self, message: str):
        self.game_state = "finished"
        
        # Отключаем все кнопки поля противника
        for i in range(10):
            for j in range(10):
                self.computer_buttons[i][j].config(state=tk.DISABLED)
        
        # Показываем корабли противника
        for i in range(10):
            for j in range(10):
                if self.computer_board.grid[i][j] == CellState.SHIP:
                    self.computer_buttons[i][j].config(bg="darkblue", text="■")
        
        self.status_label.config(text=message)
        messagebox.showinfo("Игра окончена", message)
    
    def new_game(self):
        self.player_board = GameBoard()
        self.computer_board = GameBoard()
        self.ai = ComputerAI()
        
        self.game_state = "setup"
        self.player_turn = True
        
        # Сброс интерфейса
        self.setup_button.config(state=tk.NORMAL)
        self.start_button.config(state=tk.DISABLED)
        
        # Очистка полей
        for i in range(10):
            for j in range(10):
                self.player_buttons[i][j].config(bg="lightgray", text="", state=tk.DISABLED)
                self.computer_buttons[i][j].config(bg="lightgray", text="", state=tk.DISABLED)
        
        self.computer_board.place_ships_randomly()
        self.status_label.config(text="Нажмите 'Расставить корабли автоматически' для начала")
    
    def run(self):
        self.root.mainloop()

def main():
    game = BattleshipGame()
    game.run()

if __name__ == "__main__":
    main()
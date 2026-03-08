import random
from enum import Enum
from typing import List, Dict, Optional, Set
from pydantic import BaseModel

class TileColor(str, Enum):
    BLUE = "blue"
    YELLOW = "yellow"
    RED = "red"
    BLACK = "black"
    WHITE = "white"
    FIRST_PLAYER = "first_player"

class GameState(BaseModel):
    num_players: int
    factories: List[List[TileColor]]
    center_pot: List[TileColor]
    bag: List[TileColor]
    discard_pile: List[TileColor]
    players: List[Dict]
    current_player_idx: int
    is_game_over: bool = False

class AzulEngine:
    def __init__(self, num_players: int):
        self.num_players = num_players
        self.bag = [color for color in TileColor if color != TileColor.FIRST_PLAYER] * 20
        random.shuffle(self.bag)
        self.discard_pile = []
        self.factories = [[] for _ in range(self._get_num_factories())]
        self.center_pot = []
        self.current_player_idx = 0
        self.players = [self._init_player() for _ in range(num_players)]
        self.first_player_claimed = False

    def _get_num_factories(self) -> int:
        return {2: 5, 3: 7, 4: 9}[self.num_players]

    def _init_player(self) -> Dict:
        return {
            "pattern_lines": [[] for i in range(1, 6)],  # 5 lines with 1 to 5 slots
            "wall": [[None for _ in range(5)] for _ in range(5)],
            "floor_line": [],
            "score": 0
        }

    def start_round(self):
        # 🏺 Filling factories
        for i in range(len(self.factories)):
            for _ in range(4):
                if not self.bag:
                    if not self.discard_pile:
                        break # No more tiles
                    self.bag = self.discard_pile[:]
                    self.discard_pile = []
                    random.shuffle(self.bag)
                if self.bag:
                    self.factories[i].append(self.bag.pop())
        
        self.center_pot = [TileColor.FIRST_PLAYER]
        self.first_player_claimed = False

    def take_from_factory(self, factory_idx: int, color: TileColor, pattern_line_idx: Optional[int]) -> bool:
        if factory_idx < 0 or factory_idx >= len(self.factories):
            return False
        
        factory = self.factories[factory_idx]
        if color not in factory:
            return False
        
        # Pick chosen tiles
        taken_tiles = [t for t in factory if t == color]
        # Move others to center
        remaining = [t for t in factory if t != color]
        self.center_pot.extend(remaining)
        self.factories[factory_idx] = []
        
        self._place_tiles(taken_tiles, pattern_line_idx)
        self._next_turn()
        return True

    def take_from_center(self, color: TileColor, pattern_line_idx: Optional[int]) -> bool:
        if color not in self.center_pot or color == TileColor.FIRST_PLAYER:
            return False
        
        taken_tiles = [t for t in self.center_pot if t == color]
        self.center_pot = [t for t in self.center_pot if t != color]
        
        # Check if first player marker is there
        if TileColor.FIRST_PLAYER in self.center_pot:
            self.players[self.current_player_idx]["floor_line"].append(TileColor.FIRST_PLAYER)
            self.center_pot.remove(TileColor.FIRST_PLAYER)
            self.first_player_claimed = True

        self._place_tiles(taken_tiles, pattern_line_idx)
        self._next_turn()
        return True

    def _place_tiles(self, tiles: List[TileColor], line_idx: Optional[int]):
        player = self.players[self.current_player_idx]
        
        if line_idx is None: # Placed directly on floor
            player["floor_line"].extend(tiles)
            return

        # Pattern line logic
        line = player["pattern_lines"][line_idx]
        max_size = line_idx + 1
        
        # Validity check: line must be empty or same color
        if line and line[0] != tiles[0]:
            player["floor_line"].extend(tiles) # Invalid move, penalties!
            return

        # Add to line
        space_left = max_size - len(line)
        to_add = tiles[:space_left]
        overflow = tiles[space_left:]
        
        player["pattern_lines"][line_idx].extend(to_add)
        player["floor_line"].extend(overflow)

    def _next_turn(self):
        self.current_player_idx = (self.current_player_idx + 1) % self.num_players

    async def end_round(self):
        # 🧱 Wall-tiling and Scoring
        for player_idx, player in enumerate(self.players):
            for line_idx, line in enumerate(player["pattern_lines"]):
                if len(line) == (line_idx + 1):
                    color = line[0]
                    # Move one tile to wall
                    row = line_idx
                    col = self._get_wall_column(row, color)
                    player["wall"][row][col] = color
                    
                    # Score tile
                    points = self._score_tile_placement(player["wall"], row, col)
                    player["score"] += points
                    
                    # Move remaining to discard
                    remaining = line[1:]
                    self.discard_pile.extend(remaining)
                    player["pattern_lines"][line_idx] = []
            
            # Penalties from floor line
            penalties = self._calculate_floor_penalties(player["floor_line"])
            player["score"] = max(0, player["score"] - penalties)
            
            # Clear floor line
            for tile in player["floor_line"]:
                if tile != TileColor.FIRST_PLAYER:
                    self.discard_pile.extend([tile])
            player["floor_line"] = []

    def _get_wall_column(self, row_idx: int, color: TileColor) -> int:
        # Standard wall pattern: Each row is shifted by 1
        # Row 0: B Y R K W
        # Row 1: W B Y R K
        # ...
        colors_order = [TileColor.BLUE, TileColor.YELLOW, TileColor.RED, TileColor.BLACK, TileColor.WHITE]
        return (colors_order.index(color) + row_idx) % 5

    def _score_tile_placement(self, wall: List[List[Optional[TileColor]]], row: int, col: int) -> int:
        # 1 point initially
        # Count adjacent in row
        row_count = 0
        # Check right
        c = col + 1
        while c < 5 and wall[row][c] is not None:
            row_count += 1
            c += 1
        # Check left
        c = col - 1
        while c >= 0 and wall[row][c] is not None:
            row_count += 1
            c -= 1
        
        # Count adjacent in col
        col_count = 0
        # Check down
        r = row + 1
        while r < 5 and wall[r][col] is not None:
            col_count += 1
            r += 1
        # Check up
        r = row - 1
        while r >= 0 and wall[r][col] is not None:
            col_count += 1
            r -= 1
        
        score = 1
        if row_count > 0:
            score += row_count
        if col_count > 0:
            score += (col_count + (1 if row_count > 0 else 0)) # If both, the new tile counts for both!
        
        # Wait, standard rules:
        # If no adjacent: 1 pt
        # If adjacent in row: score row length
        # If adjacent in col: score col length
        # If both: score row length + score col length
        final_score = 0
        if row_count == 0 and col_count == 0:
            final_score = 1
        else:
            if row_count > 0:
                final_score += (row_count + 1)
            if col_count > 0:
                final_score += (col_count + 1)
        
        return final_score

    def _calculate_floor_penalties(self, floor_line: List[TileColor]) -> int:
        penalties_scale = [1, 1, 2, 2, 2, 3, 3] # -1, -1, -2, -2, -2, -3, -3
        total = 0
        for i, _ in enumerate(floor_line):
            if i < len(penalties_scale):
                total += penalties_scale[i]
            else:
                total += 3 # Max 3 per extra
        return total

    def check_game_over(self) -> bool:
        for player in self.players:
            for row in player["wall"]:
                if all(cell is not None for cell in row):
                    self.is_game_over = True
                    return True
        return False

    def calculate_final_bonuses(self):
        for player in self.players:
            # 2 points for each complete horizontal line (already checked in check_game_over, but here we count all)
            for row in player["wall"]:
                if all(cell is not None for cell in row):
                    player["score"] += 2
            
            # 7 points for each complete vertical column
            for col_idx in range(5):
                if all(player["wall"][row_idx][col_idx] is not None for row_idx in range(5)):
                    player["score"] += 7
            
            # 10 points for each color (all 5 tiles of that color)
            colors_order = [TileColor.BLUE, TileColor.YELLOW, TileColor.RED, TileColor.BLACK, TileColor.WHITE]
            for color in colors_order:
                count = 0
                for row in player["wall"]:
                    if color in row:
                        count += 1
                if count == 5:
                    player["score"] += 10

    def get_state(self) -> GameState:
        return GameState(
            num_players=self.num_players,
            factories=self.factories,
            center_pot=self.center_pot,
            bag=self.bag,
            discard_pile=self.discard_pile,
            players=self.players,
            current_player_idx=self.current_player_idx,
            is_game_over=self.is_game_over
        )

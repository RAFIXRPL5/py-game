import random
import heapq
from typing import List, Tuple, Optional, Set

# =============================================
# 1. CLASS: GameMap
# =============================================
class GameMap:
    """
    Mengelola dunia grid 20x20.
    Menyimpan posisi bot, target, rintangan statis & dinamis.
    """
    def __init__(self, size: int = 20):
        self.size = size
        self.grid = [['.' for _ in range(size)] for _ in range(size)]
        self.static_obstacles: Set[Tuple[int, int]] = set()
        self.dynamic_obstacles: Set[Tuple[int, int]] = set()
        self.target_pos: Tuple[int, int] = (0, 0)
        self.bot_pos: Tuple[int, int] = (0, 0)
        self._generate_map()

    def _generate_map(self):
        # Tempatkan bot
        self.bot_pos = (random.randint(0, self.size-1), random.randint(0, self.size-1))
        
        # Tempatkan target (pastikan tidak sama dengan bot)
        while True:
            tx, ty = random.randint(0, self.size-1), random.randint(0, self.size-1)
            if (tx, ty) != self.bot_pos:
                self.target_pos = (tx, ty)
                break

        # Rintangan statis (~15% grid)
        num_static = max(30, self.size * self.size // 7)
        for _ in range(num_static):
            while True:
                x, y = random.randint(0, self.size-1), random.randint(0, self.size-1)
                if (x, y) not in [self.bot_pos, self.target_pos] and (x, y) not in self.static_obstacles:
                    self.static_obstacles.add((x, y))
                    break

        # Rintangan dinamis (3 buah)
        for _ in range(3):
            while True:
                x, y = random.randint(0, self.size-1), random.randint(0, self.size-1)
                if (x, y) not in [self.bot_pos, self.target_pos] and (x, y) not in self.static_obstacles:
                    self.dynamic_obstacles.add((x, y))
                    break

    def is_passable(self, x: int, y: int, blocked_memory: Set[Tuple[int, int]] = None) -> bool:
        """Cek apakah sel (x,y) bisa dilewati."""
        if not (0 <= x < self.size and 0 <= y < self.size):
            return False
        if (x, y) in self.static_obstacles:
            return False
        if (x, y) in self.dynamic_obstacles:
            return False
        if blocked_memory and (x, y) in blocked_memory:
            return False
        return True

    def get_neighbors(self, pos: Tuple[int, int], blocked_memory: Set[Tuple[int, int]] = None) -> List[Tuple[int, int]]:
        x, y = pos
        directions = [(0,1), (1,0), (0,-1), (-1,0)]  # kanan, bawah, kiri, atas
        neighbors = []
        for dx, dy in directions:
            nx, ny = x + dx, y + dy
            if self.is_passable(nx, ny, blocked_memory):
                neighbors.append((nx, ny))
        return neighbors

    def move_dynamic_obstacles(self):
        """Gerakkan rintangan dinamis secara acak (1 langkah)."""
        new_dynamic = set()
        for (x, y) in self.dynamic_obstacles:
            # Pilih arah acak
            directions = [(0,1), (1,0), (0,-1), (-1,0), (0,0)]
            dx, dy = random.choice(directions)
            nx, ny = x + dx, y + dy
            # Pastikan tetap di grid dan tidak tabrak bot/target
            if (0 <= nx < self.size and 0 <= ny < self.size and
                (nx, ny) not in [self.bot_pos, self.target_pos] and
                (nx, ny) not in self.static_obstacles):
                new_dynamic.add((nx, ny))
            else:
                new_dynamic.add((x, y))  # tetap di tempat
        self.dynamic_obstacles = new_dynamic

    def render(self):
        """Tampilkan grid di terminal."""
        display = [['.' for _ in range(self.size)] for _ in range(self.size)]
        
        # Isi rintangan
        for x, y in self.static_obstacles:
            display[x][y] = 'X'
        for x, y in self.dynamic_obstacles:
            display[x][y] = 'D'
        
        # Isi target dan bot
        tx, ty = self.target_pos
        bx, by = self.bot_pos
        display[tx][ty] = 'T'
        display[bx][by] = 'B'

        # Cetak
        print("\n" + "="*40)
        for row in display:
            print(' '.join(row))
        print("="*40)


# =============================================
# 2. CLASS: AStar
# =============================================
class AStar:
    """
    Implementasi A* Pathfinding.
    Mengembalikan jalur sebagai list koordinat dari start ke goal.
    """
    @staticmethod
    def heuristic(a: Tuple[int, int], b: Tuple[int, int]) -> int:
        """Heuristik Manhattan distance."""
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    @staticmethod
    def find_path(
        game_map: GameMap,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        blocked_memory: Set[Tuple[int, int]]
    ) -> Optional[List[Tuple[int, int]]]:
        """
        Cari jalur dari start ke goal.
        Menghindari static/dynamic obstacle + blocked_memory.
        """
        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from = {}
        g_score = {start: 0}
        f_score = {start: AStar.heuristic(start, goal)}

        while open_set:
            _, current = heapq.heappop(open_set)

            if current == goal:
                # Rekonstruksi jalur
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.reverse()
                return path

            for neighbor in game_map.get_neighbors(current, blocked_memory):
                tentative_g = g_score[current] + 1
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + AStar.heuristic(neighbor, goal)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

        return None  # Tidak ada jalur


# =============================================
# 3. CLASS: StateManager
# =============================================
class StateManager:
    """
    Mengelola state bot: SEARCH, MOVE, AVOID, REPLAN, FINISH
    """
    def __init__(self):
        self.current_state = "SEARCH"
        self.path: List[Tuple[int, int]] = []
        self.path_index = 0
        self.blocked_memory: Set[Tuple[int, int]] = set()
        self.avoid_cooldown = 0  # hindari fluktuasi state AVOID

    def transition_to(self, new_state: str):
        if self.current_state != new_state:
            print(f"[STATE CHANGE] {self.current_state} → {new_state}")
            self.current_state = new_state


# =============================================
# 4. CLASS: BotAI
# =============================================
class BotAI:
    """
    Otak bot AI advanced.
    Menggunakan FSM + A* + memory.
    """
    def __init__(self, game_map: GameMap):
        self.game_map = game_map
        self.state_manager = StateManager()

    def is_near_dynamic_obstacle(self, pos: Tuple[int, int], distance: int = 2) -> bool:
        """Cek apakah ada rintangan dinamis dalam radius 'distance'."""
        x, y = pos
        for dx in range(-distance, distance+1):
            for dy in range(-distance, distance+1):
                if abs(dx) + abs(dy) <= distance:
                    nx, ny = x + dx, y + dy
                    if (nx, ny) in self.game_map.dynamic_obstacles:
                        return True
        return False

    def update(self):
        """Update logika bot setiap frame/langkah."""
        bot_pos = self.game_map.bot_pos
        target_pos = self.game_map.target_pos

        # Cek apakah sudah sampai
        if bot_pos == target_pos:
            self.state_manager.transition_to("FINISH")
            return False  # Berhenti

        # Atur cooldown AVOID
        if self.state_manager.avoid_cooldown > 0:
            self.state_manager.avoid_cooldown -= 1

        # === PERILAKU BERDASARKAN STATE ===
        if self.state_manager.current_state == "SEARCH":
            path = AStar.find_path(self.game_map, bot_pos, target_pos, self.state_manager.blocked_memory)
            if path:
                self.state_manager.path = path
                self.state_manager.path_index = 0
                self.state_manager.transition_to("MOVE")
            else:
                print("❌ Tidak ada jalur awal ditemukan!")
                return False

        elif self.state_manager.current_state == "MOVE":
            # Cek ancaman dinamis
            if self.is_near_dynamic_obstacle(bot_pos, distance=2) and self.state_manager.avoid_cooldown == 0:
                self.state_manager.transition_to("AVOID")
                return True

            # Ambil langkah berikutnya
            if self.state_manager.path_index < len(self.state_manager.path):
                next_pos = self.state_manager.path[self.state_manager.path_index]
                # Cek apakah jalur masih valid
                if not self.game_map.is_passable(*next_pos, self.state_manager.blocked_memory):
                    self.state_manager.blocked_memory.add(next_pos)
                    self.state_manager.transition_to("REPLAN")
                else:
                    self.game_map.bot_pos = next_pos
                    self.state_manager.path_index += 1
            else:
                # Jalur habis tapi belum sampai → replan
                self.state_manager.transition_to("REPLAN")

        elif self.state_manager.current_state == "AVOID":
            # Gerak acak aman selama 1-2 langkah
            safe_moves = self.game_map.get_neighbors(bot_pos, self.state_manager.blocked_memory)
            if safe_moves:
                self.game_map.bot_pos = random.choice(safe_moves)
            self.state_manager.avoid_cooldown = 2  # cooldown 2 langkah
            self.state_manager.transition_to("REPLAN")

        elif self.state_manager.current_state == "REPLAN":
            # Hitung ulang jalur
            path = AStar.find_path(self.game_map, bot_pos, target_pos, self.state_manager.blocked_memory)
            if path:
                self.state_manager.path = path
                self.state_manager.path_index = 0
                self.state_manager.transition_to("MOVE")
            else:
                print("⚠️  Gagal replan – terjebak?")
                # Tambah lokasi saat ini ke blocked memory sebagai upaya escape
                self.state_manager.blocked_memory.add(bot_pos)
                # Coba gerak acak
                safe_moves = self.game_map.get_neighbors(bot_pos, self.state_manager.blocked_memory)
                if safe_moves:
                    self.game_map.bot_pos = random.choice(safe_moves)
                else:
                    return False  # Benar-benar stuck

        return True  # Lanjut simulasi


# =============================================
# MAIN SIMULASI
# =============================================
def main():
    print("🚀 MEMULAI SIMULASI BOT AI ADVANCED")
    print("Grid: 20x20 | Target: T | Bot: B | Static: X | Dynamic: D\n")

    game_map = GameMap(size=20)
    bot = BotAI(game_map)

    steps = 0
    max_steps = 100  # batas maksimal langkah

    game_map.render()

    while steps < max_steps:
        if not bot.update():
            break

        # Gerakkan rintangan dinamis SETIAP LANGKAH
        game_map.move_dynamic_obstacles()

        steps += 1
        game_map.render()
        print(f"Langkah: {steps} | State: {bot.state_manager.current_state}")

        if bot.state_manager.current_state == "FINISH":
            print(f"\n🎉 TARGET TERCAPAI dalam {steps} langkah!")
            break

    if steps >= max_steps and bot.state_manager.current_state != "FINISH":
        print("\n⏰ Batas langkah tercapai. Bot belum mencapai target.")

if __name__ == "__main__":
    main()
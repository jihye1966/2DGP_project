class Stage3Beast:
    COLUMNS = 8
    ROWS = 4
    PHASE_DURATIONS = {
        "wander": 3.0,
        "turn": 1.0,
        "scan": 2.0,
    }
    EATEN_DURATION = 1.0
    TIME_EPSILON = 1e-9
    DETECTION_RANGE = 360.0
    DRAW_SIZE = 520

    def __init__(self, image, x, ground_y):
        self.image = image
        self.x = float(x)
        self.y = float(ground_y)
        self.phase = "wander"
        self.phase_time = 0.0
        self.frame = 0

    @property
    def row(self):
        return {
            "wander": 0,
            "turn": 1,
            "scan": 2,
            "eaten": 3,
            "finished": 3,
        }[self.phase]

    @property
    def turning(self):
        return self.phase == "turn"

    @property
    def eating(self):
        return self.phase == "eaten"

    @property
    def finished(self):
        return self.phase == "finished"

    def update(self, dt, player_x, player_occluded):
        if self.phase == "finished":
            return
        if self.phase == "eaten":
            self._advance_eaten_animation(dt)
            return

        self.phase_time += dt
        if (
            self.phase == "scan"
            and not player_occluded
            and abs(player_x - self.x) <= self.DETECTION_RANGE
        ):
            self.phase = "eaten"
            self.phase_time = 0.0
            self.frame = 0
            return

        duration = self.PHASE_DURATIONS[self.phase]
        self.frame = min(
            self.COLUMNS - 1,
            int(self.phase_time * self.COLUMNS / duration),
        )
        if self.phase_time + self.TIME_EPSILON >= duration:
            next_phase = {
                "wander": "turn",
                "turn": "scan",
                "scan": "wander",
            }[self.phase]
            self.phase = next_phase
            self.phase_time = 0.0
            self.frame = 0

    def _advance_eaten_animation(self, dt):
        self.phase_time += dt
        self.frame = min(
            self.COLUMNS - 1,
            int(self.phase_time * self.COLUMNS / self.EATEN_DURATION),
        )
        if self.phase_time + self.TIME_EPSILON >= self.EATEN_DURATION:
            self.phase = "finished"
            self.frame = self.COLUMNS - 1

    def reset(self):
        self.phase = "wander"
        self.phase_time = 0.0
        self.frame = 0

    def draw(self):
        left = round(self.frame * self.image.w / self.COLUMNS)
        right = round((self.frame + 1) * self.image.w / self.COLUMNS)
        top = self.image.h - round(self.row * self.image.h / self.ROWS)
        bottom = self.image.h - round((self.row + 1) * self.image.h / self.ROWS)
        self.image.clip_composite_draw(
            left,
            bottom,
            right - left,
            top - bottom,
            0,
            "",
            self.x,
            self.y + self.DRAW_SIZE / 2,
            self.DRAW_SIZE,
            self.DRAW_SIZE,
        )


class Stage3Tree:
    OCCLUSION_WIDTH_RATIO = 0.56

    def __init__(self, image, x, ground_y, width, height):
        self.image = image
        self.x = float(x)
        self.ground_y = float(ground_y)
        self.width = width
        self.height = height

    def occludes_player(self, player_x):
        return abs(player_x - self.x) <= self.width * self.OCCLUSION_WIDTH_RATIO / 2

    def draw(self):
        self.image.draw(
            self.x,
            self.ground_y + self.height / 2,
            self.width,
            self.height,
        )

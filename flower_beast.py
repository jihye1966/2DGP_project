class FlowerBeast:
    COLUMNS = 8
    ROWS = 3
    FRAME_INTERVAL = 0.1

    def __init__(self, image, x, ground_y):
        self.image = image
        self.x = x
        self.y = ground_y
        self.ground_y = ground_y
        self.state = "dormant"
        self.frame = 0
        self.frame_time = 0.0
        self.speed = 300.0
        self.direction = 1
        self.patrol_bounds = None

    @property
    def active_animation(self):
        return self.state in ("transforming", "attacking")

    def trigger(self):
        if self.state == "dormant":
            self.state = "transforming"
            self.frame = 0
            self.frame_time = 0.0

    def update(self, dt, player_x):
        if self.state == "dormant":
            return
        if self.state == "chasing":
            self.direction = 1 if player_x > self.x else -1
            self.x += self.direction * self.speed * dt
            self._animate(dt, 1)
        elif self.state == "patrolling":
            left, right = self.patrol_bounds
            self.x += self.direction * self.speed * dt
            if self.x <= left:
                self.x = left
                self.direction = 1
            elif self.x >= right:
                self.x = right
                self.direction = -1
            self._animate(dt, 1)
        elif self.state == "transforming":
            self._animate(dt, 0)
            if self.state == "transforming" and self.frame == 7:
                self.state = "chasing"
                self.frame = 0
                self.frame_time = 0.0
        elif self.state == "attacking":
            self._animate(dt, 2)

    def start_patrolling(self, bounds):
        if self.state == "chasing":
            self.state = "patrolling"
            self.direction = 1 if self.x < (bounds[0] + bounds[1]) / 2 else -1
        self.patrol_bounds = bounds

    def resume_chasing(self):
        if self.state == "patrolling":
            self.state = "chasing"
            self.patrol_bounds = None

    def attack(self):
        if self.state == "chasing":
            self.state = "attacking"
            self.frame = 0
            self.frame_time = 0.0

    def _animate(self, dt, row):
        self.frame_time += dt
        if self.frame_time < self.FRAME_INTERVAL:
            return
        self.frame = (self.frame + 1) % self.COLUMNS
        self.frame_time = 0.0
        if row == 2 and self.frame == 0:
            self.state = "dead"

    def draw(self):
        row = (
            0
            if self.state == "dormant"
            else 1
            if self.state in ("chasing", "patrolling")
            else 2
            if self.state in ("attacking", "dead")
            else 0
        )
        frame = 0 if self.state == "dormant" else self.frame
        left = round(frame * self.image.w / self.COLUMNS)
        right = round((frame + 1) * self.image.w / self.COLUMNS)
        top = self.image.h - round(row * self.image.h / self.ROWS)
        bottom = self.image.h - round((row + 1) * self.image.h / self.ROWS)
        self.image.clip_composite_draw(
            left,
            bottom,
            right - left,
            top - bottom,
            0,
            "h" if self.direction < 0 else "",
            self.x,
            self.y + 72,
            220 if self.state == "attacking" else 180,
            220 if self.state == "attacking" else 180,
        )

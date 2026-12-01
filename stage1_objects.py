from pico2d import draw_rectangle


class Rock:
    """Stage 1 PART 2의 평평한 바위 플랫폼."""

    WIDTH = 196
    HEIGHT = 110
    COLLISION_HEIGHT = 84
    DRAW_BOTTOM_OFFSET = 5

    def __init__(self, image, center_x, ground_y):
        self.image = image
        self.left = center_x - self.WIDTH / 2
        self.right = center_x + self.WIDTH / 2
        self.top = ground_y + self.COLLISION_HEIGHT
        self.bottom = ground_y

    def draw(self):
        draw_bottom = self.bottom - self.DRAW_BOTTOM_OFFSET
        self.image.draw(
            (self.left + self.right) / 2,
            draw_bottom + self.HEIGHT / 2,
            self.WIDTH,
            self.HEIGHT,
        )
        draw_rectangle(
            self.left,
            self.bottom,
            self.right,
            self.top,
            255,
            0,
            0,
            255,
            False,
        )

    def contains_x(self, x, half_width=26):
        return self.left - half_width < x < self.right + half_width


class Bush:
    """PART 2에서 E키로 숨기 애니메이션을 재생하는 덤불."""

    WIDTH = 330
    HEIGHT = 160
    COLUMNS = 4
    ROWS = 2
    FRAME_INTERVAL = 0.1

    def __init__(self, static_image, animation_image, center_x, ground_y):
        self.static_image = static_image
        self.animation_image = animation_image
        self.x = center_x
        self.ground_y = ground_y
        self.frame = 0
        self.frame_time = 0.0
        self.direction = 1
        self.animating = False
        self.hidden = False

    def can_interact(self, player_x):
        return abs(player_x - self.x) <= 150

    def toggle_visibility(self):
        if self.animating:
            return
        if self.hidden:
            self.animating = True
            self.frame = self.COLUMNS * self.ROWS - 1
            self.frame_time = 0.0
            self.direction = -1
        else:
            self.animating = True
            self.frame = 0
            self.frame_time = 0.0
            self.direction = 1

    def update(self, dt):
        if not self.animating:
            return
        self.frame_time += dt
        if self.frame_time < self.FRAME_INTERVAL:
            return
        self.frame_time -= self.FRAME_INTERVAL
        self.frame += self.direction
        if self.frame >= self.COLUMNS * self.ROWS:
            self.frame = self.COLUMNS * self.ROWS - 1
            self.animating = False
            self.hidden = True
        elif self.frame < 0:
            self.frame = 0
            self.animating = False
            self.hidden = False

    def draw(self):
        if not self.animating:
            self.static_image.draw(
                self.x,
                self.ground_y + self.HEIGHT / 2,
                self.WIDTH,
                self.HEIGHT,
            )
            draw_rectangle(
                self.x - self.WIDTH / 2,
                self.ground_y,
                self.x + self.WIDTH / 2,
                self.ground_y + self.HEIGHT,
                255,
                0,
                0,
                255,
                False,
            )
            return
        column = self.frame % self.COLUMNS
        row = self.frame // self.COLUMNS
        left = column * self.animation_image.w // self.COLUMNS
        right = (column + 1) * self.animation_image.w // self.COLUMNS
        top = self.animation_image.h - row * self.animation_image.h // self.ROWS
        bottom = self.animation_image.h - (row + 1) * self.animation_image.h // self.ROWS
        self.animation_image.clip_composite_draw(
            left,
            bottom,
            right - left,
            top - bottom,
            0,
            "",
            self.x,
            self.ground_y + self.HEIGHT / 2,
            self.WIDTH,
            self.HEIGHT,
        )

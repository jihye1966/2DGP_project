from pico2d import draw_rectangle


class Platform:
    def __init__(self, left, right, top, image=None, width=0, height=0, center_x=0):
        self.left = left
        self.right = right
        self.top = top
        self.image = image
        self.width = width
        self.height = height
        self.center_x = center_x or (left + right) / 2

    def draw(self):
        if self.image is not None:
            self.image.draw(self.center_x, self.top - self.height / 2, self.width, self.height)

    def supports(self, x):
        return self.left - 26 < x < self.right + 26


class FlowerPlatform(Platform):
    """E키로 작동하는 꽃 슈퍼점프 발판."""

    COLUMNS = 4
    ROWS = 2
    FRAME_INTERVAL = 0.1

    def __init__(self, image, left, right, top, width=None, height=220, bottom=None):
        super().__init__(
            left,
            right,
            top,
            image,
            width if width is not None else right - left + 100,
            height,
            (left + right) / 2,
        )
        self.frame = 0
        self.frame_time = 0.0
        self.bouncing = False
        self.active = False
        self.bottom = top - self.height if bottom is None else bottom

    def activate(self):
        if not self.active and not self.bouncing:
            self.active = True
            return True
        return False

    def bounce(self):
        if not self.active or self.bouncing:
            return False
        self.active = False
        self.bouncing = True
        self.frame = 4
        self.frame_time = 0.0
        return True

    def update(self, dt):
        if not self.bouncing:
            return
        self.frame_time += dt
        if self.frame_time >= self.FRAME_INTERVAL:
            self.frame = (self.frame + 1) % (self.COLUMNS * self.ROWS)
            self.frame_time = 0.0
            if self.frame == 0:
                self.bouncing = False

    def draw(self):
        if self.image is not None:
            column = self.frame % self.COLUMNS
            row = self.frame // self.COLUMNS
            left = round(column * self.image.w / self.COLUMNS)
            right = round((column + 1) * self.image.w / self.COLUMNS)
            top = self.image.h - round(row * self.image.h / self.ROWS)
            bottom = self.image.h - round((row + 1) * self.image.h / self.ROWS)
            self.image.clip_composite_draw(
                left,
                bottom,
                right - left,
                top - bottom,
                0,
                "",
                self.center_x,
                self.bottom + self.height / 2,
                self.width,
                self.height,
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

    def reset(self):
        self.frame = 0
        self.frame_time = 0.0
        self.bouncing = False
        self.active = False


class MushroomPlatform(Platform):
    COLUMNS = 4
    ROWS = 2

    def __init__(self, image, center_x, top):
        super().__init__(center_x - 75, center_x + 75, top, image, 220, 140, center_x)
        self.frame = 0
        self.frame_time = 0.0
        self.bouncing = False
        self.active = False

    def update(self, dt):
        if not self.bouncing:
            return
        self.frame_time += dt
        if self.frame_time >= 0.1:
            self.frame = (self.frame + 1) % (self.COLUMNS * self.ROWS)
            self.frame_time = 0.0
            if self.frame == 0:
                self.bouncing = False

    def bounce(self):
        if not self.active or self.bouncing:
            return False
        self.active = False
        self.bouncing = True
        self.frame = 4
        self.frame_time = 0.0
        return True

    def activate(self):
        if not self.active and not self.bouncing:
            self.active = True
            return True
        return False

    def reset(self):
        self.frame = 0
        self.frame_time = 0.0
        self.bouncing = False
        self.active = False

    def draw(self):
        column = self.frame % self.COLUMNS
        row = self.frame // self.COLUMNS
        left = round(column * self.image.w / self.COLUMNS)
        right = round((column + 1) * self.image.w / self.COLUMNS)
        top = self.image.h - round(row * self.image.h / self.ROWS)
        bottom = self.image.h - round((row + 1) * self.image.h / self.ROWS)
        visual_bottom = self.top - 100
        self.image.clip_composite_draw(
            left,
            bottom,
            right - left,
            top - bottom,
            0,
            "",
            self.center_x,
            visual_bottom + self.height / 2,
            self.width,
            self.height,
        )
        draw_rectangle(
            self.left,
            self.top - 80,
            self.right,
            self.top,
            255,
            0,
            0,
            255,
            False,
        )


class ObstaclePlatform(Platform):
    """Stage 2 추격 구간의 그루터기와 바위."""

    def __init__(
        self,
        image,
        center_x,
        ground_y,
        width=120,
        height=120,
        collision_width=105,
        collision_height=95,
    ):
        super().__init__(
            center_x - collision_width / 2,
            center_x + collision_width / 2,
            ground_y + collision_height,
            image,
            width,
            height,
            center_x,
        )
        self.bottom = ground_y

    def draw(self):
        self.image.draw(
            self.center_x,
            self.bottom + self.height / 2,
            self.width,
            self.height,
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


class StoneBridge(Platform):
    SURFACE_RATIO = 0.38

    def __init__(self, image, left, right, top, draw_width):
        width = draw_width
        height = width * image.h / image.w
        super().__init__(
            left,
            right,
            top,
            image,
            width,
            height,
            (left + right) / 2,
        )
        self.draw_center_y = top - (0.5 - self.SURFACE_RATIO) * height

    def draw(self):
        self.image.draw(
            self.center_x,
            self.draw_center_y,
            self.width,
            self.height,
        )

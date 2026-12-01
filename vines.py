from pico2d import draw_rectangle


class HangingVine:
    WIDTH = 150
    HEIGHT = 260
    COLLISION_WIDTH = 150
    COLLISION_BOTTOM_OFFSET = 58
    DRAW_Y_OFFSET = 190

    def __init__(
        self,
        image,
        x,
        ground_y,
        width=WIDTH,
        height=HEIGHT,
        collision_width=None,
        collision_bottom_offset=COLLISION_BOTTOM_OFFSET,
        draw_y_offset=DRAW_Y_OFFSET,
    ):
        self.image = image
        self.x = x
        self.center_x = x
        self.ground_y = ground_y
        self.width = width
        self.height = height
        self.collision_width = width if collision_width is None else collision_width
        self.draw_y_offset = draw_y_offset
        self.collision_bottom = ground_y + collision_bottom_offset
        self.collision_top = ground_y + draw_y_offset + height / 2
        self.left = x - self.collision_width / 2
        self.right = x + self.collision_width / 2

    def blocks(self, player):
        box_left, box_bottom, box_right, box_top = player.collision_box
        overlaps_x = box_right > self.left and box_left < self.right
        overlaps_y = box_top > self.collision_bottom and box_bottom < self.collision_top
        return overlaps_x and overlaps_y

    def resolve(self, player, previous_x):
        if not self.blocks(player):
            return False
        half_width = (player.collision_box[2] - player.collision_box[0]) / 2
        if previous_x <= self.x:
            player.x = self.left - half_width
        else:
            player.x = self.right + half_width
        return True

    def draw(self):
        self.image.draw(
            self.x,
            self.ground_y + self.draw_y_offset,
            self.width,
            self.height,
        )
        draw_rectangle(
            self.left,
            self.collision_bottom,
            self.right,
            self.collision_top,
            255,
            0,
            0,
            255,
            False,
        )


class HidingVine:
    COLUMNS = 4
    ROWS = 2
    FRAME_COUNT = COLUMNS * ROWS
    FRAME_INTERVAL = 0.1
    BUSH_WIDTH = 210
    BUSH_HEIGHT = 210
    BUSH_Y_OFFSET = 57
    ANIMATION_WIDTH = 330
    ANIMATION_HEIGHT = 160
    ANIMATION_X_OFFSET = -45
    ANIMATION_Y_OFFSET = 70
    EMERGE_X_OFFSET = -160

    def __init__(self, bush_image, animation_image, x, ground_y):
        self.bush_image = bush_image
        self.animation_image = animation_image
        self.x = x
        self.center_x = x
        self.ground_y = ground_y
        self.hidden = False
        self.animating = False
        self.direction = 1
        self.frame = 0
        self.frame_time = 0.0

    def can_interact(self, player_x):
        return abs(player_x - self.x) <= 120

    def toggle(self):
        if self.animating:
            return False
        self.direction = -1 if self.hidden else 1
        self.frame = self.FRAME_COUNT - 1 if self.hidden else 0
        self.frame_time = 0.0
        self.animating = True
        return True

    def update(self, dt):
        if not self.animating:
            return False
        self.frame_time += dt
        while self.frame_time >= self.FRAME_INTERVAL:
            self.frame_time -= self.FRAME_INTERVAL
            next_frame = self.frame + self.direction
            if not 0 <= next_frame < self.FRAME_COUNT:
                self.hidden = self.direction > 0
                self.animating = False
                return True
            self.frame = next_frame
        return False

    def draw(self):
        if not self.animating:
            self.bush_image.draw(
                self.x,
                self.ground_y + self.BUSH_Y_OFFSET,
                self.BUSH_WIDTH,
                self.BUSH_HEIGHT,
            )
            return
        frame_width = self.animation_image.w // self.COLUMNS
        frame_height = self.animation_image.h // self.ROWS
        column = self.frame % self.COLUMNS
        row = self.frame // self.COLUMNS
        left = column * frame_width
        top = self.animation_image.h - row * frame_height
        bottom = top - frame_height
        self.animation_image.clip_composite_draw(
            left,
            bottom,
            frame_width,
            frame_height,
            0,
            "",
            self.x + self.ANIMATION_X_OFFSET,
            self.ground_y + self.ANIMATION_Y_OFFSET,
            self.ANIMATION_WIDTH,
            self.ANIMATION_HEIGHT,
        )


class VineBarrier:
    COLUMNS = 4
    ROWS = 2
    CUT_FRAMES = 8
    FRAME_INTERVAL = 0.1
    CUT_DRAW_WIDTH = 292
    CUT_DRAW_HEIGHT = 219

    def __init__(self, image, cut_sheet, x, ground_y):
        self.image = image
        self.cut_sheet = cut_sheet
        self.x = x
        self.center_x = x
        self.ground_y = ground_y
        self.width = 232
        self.height = 232
        self.collision_width = 160
        self.left = x - self.collision_width / 2
        self.right = x + self.collision_width / 2
        self.cut = False
        self.cutting = False
        self.frame = 0
        self.frame_time = 0.0

    def can_interact(self, player_x):
        return not self.cut and abs(player_x - self.x) < 150

    def start_cut(self):
        if not self.cut and not self.cutting:
            self.cutting = True
            self.frame = 0
            self.frame_time = 0.0

    def update(self, dt):
        if not self.cutting:
            return
        self.frame_time += dt
        if self.frame_time >= self.FRAME_INTERVAL:
            self.frame += 1
            self.frame_time -= self.FRAME_INTERVAL
            if self.frame >= self.CUT_FRAMES:
                self.cutting = False
                self.cut = True

    def blocks(self, player):
        if self.cut or self.cutting:
            return False
        box_left, _, box_right, _ = player.collision_box
        return box_right > self.left and box_left < self.right

    def resolve(self, player, previous_x):
        if not self.blocks(player):
            return False
        half_width = (player.collision_box[2] - player.collision_box[0]) / 2
        if previous_x <= self.x:
            player.x = self.left - half_width
        else:
            player.x = self.right + half_width
        return True

    def draw(self):
        if self.cut:
            return
        if not self.cutting:
            self.image.draw(
                self.x,
                self.ground_y + self.height / 2,
                self.width,
                self.height,
            )
            return
        frame_width = self.cut_sheet.w // self.COLUMNS
        frame_height = self.cut_sheet.h // self.ROWS
        column = self.frame % self.COLUMNS
        row = self.frame // self.COLUMNS
        left = column * frame_width
        top = self.cut_sheet.h - row * frame_height
        bottom = top - frame_height
        self.cut_sheet.clip_composite_draw(
            left,
            bottom,
            frame_width,
            frame_height,
            0,
            "",
            self.x - 30,
            self.ground_y + 110,
            self.CUT_DRAW_WIDTH,
            self.CUT_DRAW_HEIGHT,
        )

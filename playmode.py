"""Stage 1 튜토리얼과 Stage 2~4의 기본 모드 구조."""

import os
import random

from pico2d import (
    SDLK_e,
    SDLK_ESCAPE,
    SDLK_r,
    SDL_MOUSEBUTTONDOWN,
    SDL_KEYDOWN,
    SDL_KEYUP,
    load_font,
    draw_rectangle,
    load_image,
)

import game_framework
from flower_beast import FlowerBeast
from player import Player, PlayerState
from platforms import (
    FlowerPlatform,
    MushroomPlatform,
    ObstaclePlatform,
    StoneBridge,
)
from stage1_objects import Bush, Rock
from stage3_objects import Stage3Beast, Stage3Tree
from vines import HangingVine, HidingVine, VineBarrier


class StageBase:
    ground_y = 105

    def __init__(self):
        self.player = None
        self.held_keys = set()

    def init(self):
        self.player = Player(150, self.ground_y)

    def finish(self):
        self.player = None

    def handle_events(self, events):
        for event in events:
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    game_framework.quit()
                self.held_keys.add(event.key)
                self.player.handle_key_down(event.key)
            elif event.type == SDL_KEYUP:
                self.held_keys.discard(event.key)
                self.player.handle_key_up(event.key)

    def update(self):
        self.player.update(1.0 / 60.0, self.held_keys, min_x=35, max_x=1245)

    def draw(self):
        draw_rectangle(0, 0, game_framework.SCREEN_WIDTH, self.ground_y)
        draw_rectangle(0, self.ground_y, game_framework.SCREEN_WIDTH, game_framework.SCREEN_HEIGHT)
        self.player.draw()


class Stage1(StageBase):
    """공용 숲 배경을 사용하는 Movement/Action 튜토리얼."""

    PART_MOVEMENT = 1
    PART_ACTION = 2
    BACKGROUND_NAME = "stage1_forest_color_matched.png"
    MOVEMENT_UI_NAME = "ui_movement_compact.png"
    ACTION_UI_NAME = "ui_actions_compact.png"
    ROCK_NAME = "tutorial_flat_top_rock.png"
    BUSH_NAME = "bush_compact_fixed_330x160.png"
    BUSH_ANIMATION_NAME = "bush_hide_bright_8frames_4x2_330x160.png"

    def __init__(self):
        super().__init__()
        self.part = self.PART_MOVEMENT
        self.part_transitioned = False
        self.background = None
        self.movement_ui = None
        self.action_ui = None
        self.rock = None
        self.bush = None
        self.scale = 1.0
        self.background_left = 0.0
        self.background_bottom = 0.0
        self.interaction_requested = False
        self.e_icon = None

    def init(self):
        root = os.path.dirname(__file__)
        self.background = load_image(os.path.join(root, self.BACKGROUND_NAME))
        self.movement_ui = load_image(os.path.join(root, self.MOVEMENT_UI_NAME))
        self.action_ui = load_image(os.path.join(root, self.ACTION_UI_NAME))
        rock_image = load_image(os.path.join(root, self.ROCK_NAME))
        bush_image = load_image(os.path.join(root, self.BUSH_NAME))
        bush_animation_image = load_image(os.path.join(root, self.BUSH_ANIMATION_NAME))
        self.e_icon = load_image(os.path.join(root, "e_icon_no_yellow_no_sword.png"))
        self.scale = min(
            game_framework.SCREEN_WIDTH / self.background.w,
            game_framework.SCREEN_HEIGHT / self.background.h,
        )
        self.background_left = (
            game_framework.SCREEN_WIDTH - self.background.w * self.scale
        ) / 2
        self.background_bottom = (
            game_framework.SCREEN_HEIGHT - self.background.h * self.scale
        ) / 2
        self.player = Player(150, self.ground_y)
        self.rock = Rock(rock_image, 720, self.ground_y)
        self.bush = Bush(bush_image, bush_animation_image, 1010, self.ground_y)

    def handle_events(self, events):
        super().handle_events(events)
        if self.player.consume_interaction():
            self.interaction_requested = True

    def update(self):
        self.bush.update(1.0 / 60.0)
        if self.interaction_requested:
            if self.part == self.PART_ACTION and self.bush.can_interact(self.player.x):
                self.bush.toggle_visibility()
            self.interaction_requested = False
        previous_y = self.player.y
        self._prepare_support_surface()
        if not self.bush.animating:
            self.player.update(1.0 / 60.0, self.held_keys, min_x=35, max_x=1270)
        self._resolve_rock_collision(previous_y)
        if (
            self.part == self.PART_MOVEMENT
            and self.player.collision_box[2] >= game_framework.SCREEN_WIDTH
            and not self.part_transitioned
        ):
            self._enter_action_part()
        elif (
            self.part == self.PART_ACTION
            and self.player.collision_box[2] >= game_framework.SCREEN_WIDTH
        ):
            from playmode import Stage2

            game_framework.change_mode(Stage2())

    def _prepare_support_surface(self):
        if self.part != self.PART_ACTION or self.rock is None:
            self.player.ground_y = self.ground_y
            return
        on_rock = self.rock.contains_x(self.player.x)
        if on_rock:
            if self.player.on_ground:
                self.player.ground_y = self.rock.top
            return
        self.player.ground_y = self.ground_y
        if self.player.on_ground and self.player.y > self.rock.top:
            self.player.y = self.rock.top
            self.player.ground_y = self.rock.top
        elif self.player.on_ground and self.player.y >= self.rock.top - 1:
            self.player.on_ground = False
            self.player.velocity_y = 0.0
        elif self.player.on_ground and abs(self.player.y - self.ground_y) > 1.0:
            self.player.on_ground = False
            self.player.velocity_y = 0.0

    def _resolve_rock_collision(self, previous_y):
        if self.part != self.PART_ACTION or self.rock is None:
            return
        rock = self.rock
        player = self.player
        if (
            not player.on_ground
            and player.velocity_y <= 0
            and previous_y >= rock.top
            and player.y <= rock.top
            and rock.contains_x(player.x)
        ):
            player.y = rock.top
            player.ground_y = rock.top
            player.velocity_y = 0.0
            player.on_ground = True
            return

        box_left, box_bottom, box_right, box_top = player.collision_box
        overlaps_height = box_top > rock.bottom and box_bottom < rock.top
        overlaps_width = box_right > rock.left and box_left < rock.right
        if overlaps_height and overlaps_width:
            if player.x < (rock.left + rock.right) / 2:
                player.x = rock.left - 26
            else:
                player.x = rock.right + 26

    def _enter_action_part(self):
        self.part_transitioned = True
        self.part = self.PART_ACTION
        self.player.x = 80
        self.player.y = self.ground_y
        self.player.ground_y = self.ground_y
        self.player.on_ground = True
        self.player.velocity_y = 0.0
        self.held_keys.clear()

    def draw(self):
        self.background.draw(
            self.background_left + self.background.w * self.scale / 2,
            self.background_bottom + self.background.h * self.scale / 2,
            self.background.w * self.scale,
            self.background.h * self.scale,
        )
        if self.part == self.PART_ACTION and self.rock is not None:
            self.rock.draw()
        if self.part == self.PART_ACTION and self.bush is not None:
            self.bush.draw()
            if self.bush.can_interact(self.player.x) and not self.bush.animating:
                self.e_icon.draw(self.bush.x, 350, 42, 42)
        if self.bush is None or (not self.bush.animating and not self.bush.hidden):
            self.player.draw()
        if self.part == self.PART_MOVEMENT:
            self.movement_ui.draw(1100, 535, 260, 310)
        else:
            self.action_ui.draw(1100, 535, 273, 242)


class Stage2(StageBase):
    """6개 구간으로 구성된 Stage 2 진행 모드."""

    TEMP_SECTION_NAMES = {
        1: "A",
        2: "B",
        3: "C",
        4: "D",
        5: "E",
        6: "F",
    }

    S21_FLOWER = 1
    S22_CHASE_START = 2
    S22_CHASE_MIDDLE = 3
    S22_CHASE_CONTINUE = 4
    S22_FLOWER_GAP = 5
    S22_STONE_BRIDGE = 6
    BACKGROUND_S21 = "stage2-1.png"
    BACKGROUND_S22 = "stage2-2.png"
    BACKGROUND_S22_GAP = "stage2_2.png"
    GROUND_BY_BACKGROUND = {
        BACKGROUND_S21: 185,
        BACKGROUND_S22: 225,
        BACKGROUND_S22_GAP: 225,
    }
    RETRY_RECT = (430, 275, 850, 445)
    GAP_LEFT = 500
    GAP_RIGHT = 900
    BEAST_GAP_EDGE_X = GAP_LEFT - 90
    BEAST_PATROL_BOUNDS = (90, 1210)

    def __init__(self, start_section=None):
        super().__init__()
        if start_section is None:
            start_section = self.S21_FLOWER
        elif start_section not in self.TEMP_SECTION_NAMES:
            raise ValueError("Invalid Stage 2 start section: %r" % start_section)
        self.start_section = start_section
        self.section = start_section
        self.background = None
        self.background_scale = 1.0
        self.background_left = 0.0
        self.background_bottom = 0.0
        self.background_name = None
        self.flower = None
        self.mushroom = None
        self.bridge = None
        self.obstacles = []
        self.obstacle_vines = []
        self.obstacle_layouts = {}
        self.obstacle_dimensions = {}
        self.beast = None
        self.hiding_vine = None
        self.player_hidden = False
        self.barrier = None
        self.e_icon = None
        self.images = {}
        self.dead = False
        self.caught = False
        self.retry_requested = False
        self.interaction_requested = False
        self.section_transitioned = False
        self.beast_chase_grace = 0.0
        self.section_name_font = None
        self.checkpoint_section = start_section
        self.checkpoint_x = 80

    def init(self):
        root = os.path.dirname(__file__)
        for name in (
            "e_icon_no_yellow_no_sword.png",
            "mushroom.png",
            "flower_beast_animation.png",
            "long_hanging_vines.png",
            "vine_barrier_original.png",
            "vine_cut_4x2_640px.png",
            "high_rock.png",
            "high_stump.png",
            "flower.png",
            "stone_bridge.png",
            "bush_compact_stage2.png",
            "bush_hide_bright_8frames_4x2_330x160.png",
            "bush_hide_dark_8frames.png",
            "ui_flowerBeast.png",
        ):
            self.images[name] = load_image(os.path.join(root, name))
        self._randomize_obstacle_layouts()
        self.e_icon = self.images["e_icon_no_yellow_no_sword.png"]
        self.section_name_font = load_font("C:/Windows/Fonts/arial.ttf", 24)
        self.player = Player(
            80,
            self.ground_y,
            sheet_name="character_dark_matched_8x5_200px.png",
        )
        self.beast = None
        self._enter_section(self.start_section)

    def _load_background(self, filename):
        root = os.path.dirname(__file__)
        self.background = load_image(os.path.join(root, filename))
        self.background_name = filename
        self.ground_y = self.GROUND_BY_BACKGROUND[filename]
        self.background_scale = min(
            game_framework.SCREEN_WIDTH / self.background.w,
            game_framework.SCREEN_HEIGHT / self.background.h,
        )
        self.background_left = (
            game_framework.SCREEN_WIDTH - self.background.w * self.background_scale
        ) / 2
        self.background_bottom = (
            game_framework.SCREEN_HEIGHT - self.background.h * self.background_scale
        ) / 2

    def _enter_section(
        self,
        section,
        reset_player=True,
        preserve_beast_gap=None,
        player_start_x=None,
    ):
        self.section = section
        self.section_transitioned = False
        self.flower = None
        self.mushroom = None
        self.bridge = None
        self.obstacles = []
        self.obstacle_vines = []
        self.hiding_vine = None
        self.player_hidden = False
        self.barrier = None
        if section == self.S21_FLOWER:
            self.beast = None
        self._load_background(self._background_for(section))
        if section == self.S21_FLOWER:
            self.flower = FlowerPlatform(
                self.images["flower.png"],
                340,
                460,
                self.ground_y + 100,
                width=190,
                height=150,
                bottom=self.ground_y,
            )
            self.mushroom = MushroomPlatform(
                self.images["mushroom.png"], 900, self.ground_y + 100
            )
        if section in (
            self.S22_CHASE_START,
            self.S22_CHASE_MIDDLE,
            self.S22_CHASE_CONTINUE,
        ):
            if self.beast is None:
                self.beast = FlowerBeast(
                    self.images["flower_beast_animation.png"], 170, self.ground_y
                )
            elif self.beast.state in ("dormant", "dead"):
                self.beast.state = "chasing"
                self.beast.frame = 0
            self._chase_obstacles(section)
            if section == self.S22_CHASE_MIDDLE:
                self.hiding_vine = HidingVine(
                    self.images["bush_compact_stage2.png"],
                    self.images["bush_hide_bright_8frames_4x2_330x160.png"],
                    550,
                    self.ground_y,
                )
            if section == self.S22_CHASE_CONTINUE:
                rock_x = next(
                    center_x
                    for obstacle_type, _, center_x in self.obstacle_layouts[section]
                    if obstacle_type == "rock"
                )
                self.mushroom = MushroomPlatform(
                    self.images["mushroom.png"],
                    rock_x - 220,
                    self.ground_y + 80,
                )
                self.hiding_vine = HidingVine(
                    self.images["bush_compact_stage2.png"],
                    self.images["bush_hide_dark_8frames.png"],
                    520,
                    self.ground_y,
                )
        elif section == self.S22_FLOWER_GAP:
            if self.beast is None:
                self.beast = FlowerBeast(
                    self.images["flower_beast_animation.png"], 170, self.ground_y
                )
            self.flower = FlowerPlatform(
                self.images["flower.png"],
                340,
                520,
                self.ground_y + 100,
                width=190,
                height=150,
                bottom=self.ground_y,
            )
            self.obstacles = self._gap_side_obstacles()
        elif section == self.S22_STONE_BRIDGE:
            self.beast = None
            self.bridge = StoneBridge(
                self.images["stone_bridge.png"],
                self.GAP_LEFT,
                self.GAP_RIGHT,
                self.ground_y,
                game_framework.SCREEN_WIDTH,
            )
            self.barrier = VineBarrier(
                self.images["vine_barrier_original.png"],
                self.images["vine_cut_4x2_640px.png"],
                1164,
                self.ground_y,
            )
        if reset_player:
            start_x = player_start_x
            if start_x is None:
                start_x = (
                    220
                    if section == self.S22_CHASE_MIDDLE
                    else 80
                )
            self._reset_player(start_x)
            self.checkpoint_section = section
            self.checkpoint_x = start_x
            if self.beast is not None and self.beast.state == "chasing":
                if preserve_beast_gap is not None:
                    self.beast.x = start_x - preserve_beast_gap
                else:
                    self.beast.x = (
                        -80
                        if section in (
                            self.S22_CHASE_MIDDLE,
                            self.S22_CHASE_CONTINUE,
                        )
                        else 140
                    )
            if section in (
                self.S22_CHASE_START,
                self.S22_CHASE_MIDDLE,
                self.S22_CHASE_CONTINUE,
            ):
                self.beast_chase_grace = 0.0

        self.held_keys.clear()

    def _background_for(self, section):
        if section == self.S21_FLOWER:
            return self.BACKGROUND_S21
        if section in (
            self.S22_CHASE_START,
            self.S22_CHASE_MIDDLE,
            self.S22_CHASE_CONTINUE,
        ):
            return self.BACKGROUND_S22
        return self.BACKGROUND_S22_GAP

    def _randomize_obstacle_layouts(self):
        asset_by_type = {
            "rock": "high_rock.png",
            "stump": "high_stump.png",
            "vine": "long_hanging_vines.png",
        }
        default_dimensions = {
            "rock": (130, 115, 80, 65),
            "stump": (140, 125, 85, 75),
        }
        self.obstacle_layouts[self.S22_CHASE_START] = []
        self.obstacle_dimensions[self.S22_CHASE_START] = {}
        self.obstacle_layouts[self.S22_CHASE_MIDDLE] = [
            (
                "vine",
                asset_by_type["vine"],
                game_framework.SCREEN_WIDTH - 60,
            ),
            (
                "stump",
                asset_by_type["stump"],
                random.randint(760, 850),
            ),
        ]
        self.obstacle_dimensions[self.S22_CHASE_MIDDLE] = dict(default_dimensions)
        self.obstacle_layouts[self.S22_CHASE_CONTINUE] = [
            (
                "vine",
                asset_by_type["vine"],
                random.randint(295, 305),
            ),
            (
                "rock",
                asset_by_type["rock"],
                random.randint(930, 960),
            ),
        ]
        self.obstacle_dimensions[self.S22_CHASE_CONTINUE] = {
            "rock": random.choice(
                ((250, 220, 220, 220), (270, 240, 230, 240))
            ),
        }

    def _chase_obstacles(self, section):
        for obstacle_type, image_name, center_x in self.obstacle_layouts[section]:
            if obstacle_type == "vine":
                if section == self.S22_CHASE_MIDDLE:
                    vine_size = (180, 290, 180, 205, 58)
                else:
                    vine_size = (150, 260, 150, 230, 98)
                (
                    width,
                    height,
                    collision_width,
                    draw_y_offset,
                    collision_bottom_offset,
                ) = vine_size
                self.obstacle_vines.append(
                    HangingVine(
                        self.images[image_name],
                        center_x,
                        self.ground_y,
                        width=width,
                        height=height,
                        collision_width=collision_width,
                        collision_bottom_offset=collision_bottom_offset,
                        draw_y_offset=draw_y_offset,
                    )
                )
                continue
            dimensions = self.obstacle_dimensions[section].get(obstacle_type)
            if dimensions is None:
                raise ValueError("Unknown chase obstacle type: %r" % obstacle_type)
            width, height, collision_width, collision_height = dimensions
            self.obstacles.append(
                ObstaclePlatform(
                    self.images[image_name],
                    center_x,
                    self.ground_y,
                    width=width,
                    height=height,
                    collision_width=collision_width,
                    collision_height=collision_height,
                )
            )

    def _gap_side_obstacles(self):
        return [
            ObstaclePlatform(self.images["high_stump.png"], 1080, self.ground_y),
        ]

    def _reset_player(self, x):
        self.player.x = x
        self.player.y = self.ground_y
        self.player.ground_y = self.ground_y
        self.player.velocity_y = 0.0
        self.player.on_ground = True
        self.player.state = PlayerState.IDLE
        self.player.frame = 0
        self.player.frame_time = 0.0

    def handle_events(self, events):
        for event in events:
            if event.type == SDL_KEYDOWN:
                if event.key == SDLK_ESCAPE:
                    game_framework.quit()
                if self.dead or self.caught:
                    if event.key == SDLK_r:
                        self.retry_requested = True
                    continue
                self.held_keys.add(event.key)
                self.player.handle_key_down(event.key)
            elif event.type == SDL_KEYUP:
                self.held_keys.discard(event.key)
                self.player.handle_key_up(event.key)
            elif event.type == SDL_MOUSEBUTTONDOWN and event.button == 1:
                click_y = game_framework.SCREEN_HEIGHT - event.y
                if self.dead and self._retry_button_contains(event.x, click_y):
                    self.retry_requested = True
        if not self.dead and not self.caught and self.player.consume_interaction():
            self.interaction_requested = True

    def update(self):
        dt = 1.0 / 60.0
        if self.dead:
            if self.retry_requested:
                self._retry()
            return
        if self.caught:
            self.beast.update(dt, self.player.x)
            if self.beast.state == "dead":
                self.caught = False
                self.dead = True
            return
        if self._go_previous_section_if_needed():
            return
        self._activate_nearby_platform()
        if self.hiding_vine is not None and self.hiding_vine.update(dt):
            self.player_hidden = self.hiding_vine.hidden
            if not self.player_hidden:
                self.player.x = self.hiding_vine.x + self.hiding_vine.EMERGE_X_OFFSET
        if self.player_hidden:
            if self.beast is not None:
                self.beast.start_patrolling(self.BEAST_PATROL_BOUNDS)
                self.beast.update(dt, self.player.x)
            return
        if self.flower is not None:
            self.flower.update(dt)
        if self.mushroom is not None:
            self.mushroom.update(dt)
        if self.barrier is not None:
            self.barrier.update(dt)
            if self.barrier.cutting:
                return
        if self.beast is not None:
            self.beast.resume_chasing()
            self.beast.update(dt, self.player.x)
            if (
                self.section == self.S22_FLOWER_GAP
                and self.beast.x > self.BEAST_GAP_EDGE_X
            ):
                self.beast.x = self.BEAST_GAP_EDGE_X
        if self.beast_chase_grace > 0.0:
            self.beast_chase_grace -= dt
        platforms = self._active_platforms()
        previous_x = self.player.x
        self._update_player_world(dt, platforms)
        if self.beast is not None and self.beast.state == "dormant" and self.player.x >= 300:
            self.beast.trigger()
        if (
            self.beast is not None
            and self.beast.state == "chasing"
            and abs(self.beast.x - self.player.x) < 55
        ):
            self.beast.attack()
            self.caught = True
        for vine in self.obstacle_vines:
            vine.resolve(self.player, previous_x)
        if self.barrier is not None:
            self.barrier.resolve(self.player, previous_x)
        self._advance_section_if_needed()

    def _activate_nearby_platform(self):
        if not self.interaction_requested:
            return
        self.interaction_requested = False
        if (
            self.hiding_vine is not None
            and self.player.on_ground
            and self.hiding_vine.can_interact(self.player.x)
            and self.hiding_vine.toggle()
        ):
            self.player_hidden = True
            self.player.x = self.hiding_vine.x
            self.player.y = self.ground_y
            self.player.ground_y = self.ground_y
            self.player.velocity_y = 0.0
            self.player.on_ground = True
            self.player.state = PlayerState.IDLE
            self.held_keys.clear()
            return
        if self.barrier is not None and self.barrier.can_interact(self.player.x):
            self.barrier.start_cut()
            self.held_keys.clear()
            return
        targets = [
            target
            for target in (self.flower, self.mushroom)
            if target is not None
        ]
        if not targets:
            return
        target = min(targets, key=lambda item: abs(self.player.x - item.center_x))
        if abs(self.player.x - target.center_x) > 220:
            return
        if (
            self.player.on_ground
            and target.supports(self.player.x)
            and target.activate()
        ):
            target.bounce()
            self._super_jump(target)

    def _super_jump(self, platform):
        self.player.on_ground = False
        self.player.ground_y = platform.top
        self.player.velocity_y = 900.0
        self.player.state = PlayerState.JUMP

    def _active_platforms(self):
        platforms = list(self.obstacles)
        if self.flower is not None:
            platforms.append(self.flower)
        if self.mushroom is not None:
            platforms.append(self.mushroom)
        if self.bridge is not None:
            platforms.append(self.bridge)
        return platforms

    def _update_player_world(self, dt, platforms):
        previous_y = self.player.y
        gap = self._in_gap(self.player.x)
        support = None
        for platform in platforms:
            if (
                platform.supports(self.player.x)
                and self.player.y >= platform.top - 1
                and (
                    not self.player.on_ground
                    or previous_y >= platform.top - 1
                )
            ):
                support = platform
                break
        if gap and support is None:
            if self.player.on_ground:
                self.player.on_ground = False
            self.player.ground_y = -10000
        else:
            self.player.ground_y = support.top if support is not None else self.ground_y
            if (
                self.player.on_ground
                and support is None
                and self.player.y != self.ground_y
            ):
                self.player.on_ground = False
        self.player.update(dt, self.held_keys, min_x=35, max_x=1270)
        for platform in platforms:
            if (
                not self.player.on_ground
                and self.player.velocity_y <= 0
                and previous_y >= platform.top
                and self.player.y <= platform.top
                and platform.supports(self.player.x)
            ):
                self.player.y = platform.top
                self.player.ground_y = platform.top
                self.player.velocity_y = 0.0
                self.player.on_ground = True
                break
        self._resolve_obstacle_sides(platforms)
        if gap and self.player.y < self.ground_y - 80:
            self._mark_dead()
        elif not gap and self.player.y < self.ground_y - 80:
            self.player.y = self.ground_y
            self.player.ground_y = self.ground_y
            self.player.velocity_y = 0.0
            self.player.on_ground = True

    def _resolve_obstacle_sides(self, platforms):
        box_left, _, box_right, box_top = self.player.collision_box
        for platform in platforms:
            if not isinstance(platform, ObstaclePlatform):
                continue
            overlaps = (
                box_right > platform.left
                and box_left < platform.right
                and box_top > platform.bottom
                and self.player.y < platform.top
            )
            if overlaps:
                if self.player.x < platform.center_x:
                    self.player.x = platform.left - 26
                else:
                    self.player.x = platform.right + 26

    def _go_previous_section_if_needed(self):
        if self.section_transitioned:
            return False
        if self.player.x > 35:
            return False
        previous_section = {
            self.S21_FLOWER: None,
            self.S22_CHASE_START: self.S21_FLOWER,
            self.S22_CHASE_MIDDLE: self.S22_CHASE_START,
            self.S22_CHASE_CONTINUE: self.S22_CHASE_MIDDLE,
            self.S22_FLOWER_GAP: self.S22_CHASE_CONTINUE,
            self.S22_STONE_BRIDGE: self.S22_FLOWER_GAP,
        }.get(self.section)
        if previous_section is None:
            self.player.x = 35
            return False
        self.section_transitioned = True
        preserve_beast_gap = (
            abs(self.player.x - self.beast.x)
            if self.beast is not None
            else None
        )
        self._enter_section(
            previous_section,
            preserve_beast_gap=preserve_beast_gap,
            player_start_x=1240,
        )
        self.held_keys.clear()
        return True

    def _advance_section_if_needed(self):
        if self.section_transitioned:
            return
        if self.player.collision_box[2] < game_framework.SCREEN_WIDTH:
            return
        self.section_transitioned = True
        next_section = {
            self.S21_FLOWER: self.S22_CHASE_START,
            self.S22_CHASE_START: self.S22_CHASE_MIDDLE,
            self.S22_CHASE_MIDDLE: self.S22_CHASE_CONTINUE,
            self.S22_CHASE_CONTINUE: self.S22_FLOWER_GAP,
            self.S22_FLOWER_GAP: self.S22_STONE_BRIDGE,
        }.get(self.section)
        if next_section is None:
            game_framework.change_mode(Stage3())
            return
        preserve_beast_gap = None
        if self.section in (
            self.S22_CHASE_START,
            self.S22_CHASE_MIDDLE,
            self.S22_CHASE_CONTINUE,
        ):
            if self.beast is not None:
                preserve_beast_gap = self.player.x - self.beast.x
        self._enter_section(next_section, preserve_beast_gap=preserve_beast_gap)

    def _in_gap(self, x):
        return (
            self.section in (self.S22_FLOWER_GAP, self.S22_STONE_BRIDGE)
            and self.GAP_LEFT < x < self.GAP_RIGHT
        )

    def _mark_dead(self):
        self.dead = True
        self.held_keys.clear()
        self.player.on_ground = False

    def _retry_button_contains(self, x, y):
        left, bottom, right, top = self.RETRY_RECT
        return left <= x <= right and bottom <= y <= top

    def _retry(self):
        self.retry_requested = False
        self.dead = False
        self.caught = False
        self.interaction_requested = False
        self.beast = None
        self._enter_section(
            self.checkpoint_section,
            player_start_x=self.checkpoint_x,
        )

    def _draw_background(self):
        self.background.draw(
            self.background_left + self.background.w * self.background_scale / 2,
            self.background_bottom + self.background.h * self.background_scale / 2,
            self.background.w * self.background_scale,
            self.background.h * self.background_scale,
        )

    def draw(self):
        self._draw_background()
        if self.section_name_font is not None:
            label = self.TEMP_SECTION_NAMES.get(self.section, "?")
            draw_rectangle(20, 660, 100, 700, 255, 255, 255, 220, True)
            draw_rectangle(20, 660, 100, 700, 0, 0, 0, 255, False)
            self.section_name_font.draw(43, 672, label, (0, 0, 0))
            if self.section == self.S22_CHASE_CONTINUE:
                draw_rectangle(110, 660, 330, 700, 255, 255, 255, 220, True)
                draw_rectangle(110, 660, 330, 700, 0, 0, 0, 255, False)
                beast_x = self.beast.x if self.beast is not None else 0.0
                debug_text = "PX %.1f  BX %.1f" % (self.player.x, beast_x)
                self.section_name_font.draw(118, 672, debug_text, (0, 0, 0))
        for obstacle in self.obstacles:
            obstacle.draw()
        if self.bridge is not None:
            self.bridge.draw()
        for vine in self.obstacle_vines:
            vine.draw()
        if self.flower is not None:
            self.flower.draw()
        if self.mushroom is not None:
            self.mushroom.draw()
        if self.hiding_vine is not None:
            self.hiding_vine.draw()
        if self.barrier is not None:
            self.barrier.draw()
        if self.beast is not None:
            self.beast.draw()
            if self.beast.state == "transforming":
                self.images["ui_flowerBeast.png"].draw(
                    self.beast.x,
                    self.beast.y + 220,
                    86,
                    86,
                )
        if (
            not self.caught
            and not self.player_hidden
            and not (self.barrier is not None and self.barrier.cutting)
        ):
            self.player.draw()
        target = None
        if self.hiding_vine is not None and self.hiding_vine.can_interact(self.player.x):
            target = self.hiding_vine
        elif self.barrier is not None and self.barrier.can_interact(self.player.x):
            target = self.barrier
        else:
            platforms = [
                platform
                for platform in (self.flower, self.mushroom)
                if platform is not None
            ]
            if platforms:
                nearest = min(
                    platforms,
                    key=lambda platform: abs(self.player.x - platform.center_x),
                )
                if abs(self.player.x - nearest.center_x) < 220:
                    target = nearest
        if (
            target is not None
            and abs(self.player.x - target.center_x) < 220
            and not self.dead
        ):
            self.e_icon.draw(target.center_x, 350, 42, 42)
        if self.dead:
            left, bottom, right, top = self.RETRY_RECT
            draw_rectangle(left, bottom, right, top, 20, 20, 20, 235, True)
            draw_rectangle(left, bottom, right, top, 255, 255, 255, 255, False)
            draw_rectangle(535, 305, 745, 385, 180, 50, 50, 255, True)
            draw_rectangle(535, 305, 745, 385, 255, 255, 255, 255, False)


class Stage3(StageBase):
    BACKGROUND_NAME = "stage3.png"
    BEAST_SHEET_NAME = "stage3_beast_animation_sheet.png"
    TREE_POSITIONS = (220, 500, 780, 1060)
    TREE_DRAW_SIZE = (190, 285)
    BEAST_UI_Y_OFFSET = 560
    BEAST_UI_SIZE = 80
    RETRY_PANEL = (380, 240, 900, 480)
    RETRY_BUTTON = (500, 290, 780, 390)
    PLAYER_START_X = 90

    def __init__(self):
        super().__init__()
        self.background = None
        self.background_scale = 1.0
        self.background_left = 0.0
        self.background_bottom = 0.0
        self.beast = None
        self.trees = []
        self.beast_sheet = None
        self.ui_stage3_beast = None
        self.retry_font = None
        self.dead = False
        self.retry_requested = False

    def init(self):
        root = os.path.dirname(__file__)
        self.background = load_image(os.path.join(root, self.BACKGROUND_NAME))
        self.beast_sheet = load_image(os.path.join(root, self.BEAST_SHEET_NAME))
        self.ui_stage3_beast = load_image(os.path.join(root, "ui_stage3Beast.png"))
        tree_images = [
            load_image(os.path.join(root, "tree1.png")),
            load_image(os.path.join(root, "tree2.png")),
        ]
        self.retry_font = load_font("C:/Windows/Fonts/arial.ttf", 32)
        self.background_scale = min(
            game_framework.SCREEN_WIDTH / self.background.w,
            game_framework.SCREEN_HEIGHT / self.background.h,
        )
        self.background_left = (
            game_framework.SCREEN_WIDTH - self.background.w * self.background_scale
        ) / 2
        self.background_bottom = (
            game_framework.SCREEN_HEIGHT - self.background.h * self.background_scale
        ) / 2

        self.ground_y = 105
        self._reset_player()
        self.beast = Stage3Beast(
            self.beast_sheet,
            game_framework.SCREEN_WIDTH / 2,
            self.ground_y,
        )
        width, height = self.TREE_DRAW_SIZE
        self.trees = [
            Stage3Tree(
                tree_images[index % len(tree_images)],
                x,
                self.ground_y,
                width,
                height,
            )
            for index, x in enumerate(self.TREE_POSITIONS)
        ]

    def handle_events(self, events):
        if self.dead:
            for event in events:
                if event.type == SDL_KEYDOWN:
                    if event.key == SDLK_ESCAPE:
                        game_framework.quit()
                    elif event.key == SDLK_r:
                        self.retry_requested = True
                elif (
                    event.type == SDL_MOUSEBUTTONDOWN
                    and event.button == 1
                    and self._retry_button_contains(
                        event.x,
                        game_framework.SCREEN_HEIGHT - event.y,
                    )
                ):
                    self.retry_requested = True
            return
        if self.beast is not None and self.beast.eating:
            for event in events:
                if event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
                    game_framework.quit()
            return
        super().handle_events(events)
        self.player.consume_interaction()

    def update(self):
        if self.dead:
            if self.retry_requested:
                self._retry()
            return

        dt = 1.0 / 60.0
        if not self.beast.eating:
            self.player.update(dt, self.held_keys, min_x=35, max_x=1245)
        player_occluded = any(
            tree.occludes_player(self.player.x) for tree in self.trees
        )
        self.beast.update(dt, self.player.x, player_occluded)
        if self.beast.finished:
            self.dead = True
            self.retry_requested = False
            self.held_keys.clear()

    def _reset_player(self):
        self.player = Player(
            self.PLAYER_START_X,
            self.ground_y,
            sheet_name="character_dark_matched_8x5_200px.png",
        )

    def _retry_button_contains(self, x, y):
        left, bottom, right, top = self.RETRY_BUTTON
        return left <= x <= right and bottom <= y <= top

    def _retry(self):
        self.dead = False
        self.retry_requested = False
        self.held_keys.clear()
        self._reset_player()
        self.beast.reset()

    def draw(self):
        self.background.draw(
            self.background_left + self.background.w * self.background_scale / 2,
            self.background_bottom + self.background.h * self.background_scale / 2,
            self.background.w * self.background_scale,
            self.background.h * self.background_scale,
        )
        self.beast.draw()
        if not self.beast.eating and not self.dead:
            self.player.draw()
        for tree in self.trees:
            tree.draw()
        if self.beast.turning:
            self.ui_stage3_beast.draw(
                self.beast.x,
                self.ground_y + self.BEAST_UI_Y_OFFSET,
                self.BEAST_UI_SIZE,
                self.BEAST_UI_SIZE,
            )
        if self.dead:
            self._draw_retry()

    def _draw_retry(self):
        draw_rectangle(0, 0, 1280, 720, 0, 0, 0, 155, True)
        left, bottom, right, top = self.RETRY_PANEL
        draw_rectangle(left, bottom, right, top, 20, 20, 20, 240, True)
        draw_rectangle(left, bottom, right, top, 255, 255, 255, 255, False)
        self.retry_font.draw(570, 405, "CAUGHT", (255, 255, 255))
        left, bottom, right, top = self.RETRY_BUTTON
        draw_rectangle(left, bottom, right, top, 180, 50, 50, 255, True)
        draw_rectangle(left, bottom, right, top, 255, 255, 255, 255, False)
        self.retry_font.draw(577, 315, "RETRY", (255, 255, 255))


class Stage4(StageBase):
    pass

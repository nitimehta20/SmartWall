import pygame
import cv2
import time
import os
import json
from datetime import datetime
from modules.gestures import GestureController

pygame.init()

WIDTH, HEIGHT = 1200, 750
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SMARTWALL | Neon Workspace")
clock = pygame.time.Clock()

BLACK = (8, 10, 22)
DARK = (15, 18, 38)
PURPLE = (170, 70, 255)
CYAN = (0, 230, 255)
WHITE = (240, 245, 255)
GREY = (130, 145, 165)
GREEN = (0, 255, 170)
PINK = (255, 60, 172)

NEON_COLORS = {
    "CYAN": CYAN,
    "PURPLE": PURPLE,
    "PINK": PINK,
    "GREEN": GREEN
}

brush_color = CYAN

BRUSH_SIZES = {5: 3, 6: 6, 7: 12}
brush_size = BRUSH_SIZES[5]
ERASER_SIZE = 42

title_font = pygame.font.SysFont("consolas", 32, bold=True)
heading_font = pygame.font.SysFont("consolas", 21, bold=True)
normal_font = pygame.font.SysFont("consolas", 16)
small_font = pygame.font.SysFont("consolas", 13)

camera = cv2.VideoCapture(0)
gesture_controller = GestureController()

camera_enabled = True
cursor_enabled = True
gesture_sensitivity = 0.05
brightness = 100

gesture_controller.set_sensitivity(gesture_sensitivity)

selected_panel = "DASHBOARD"
success = False
gesture = None

cursor_x, cursor_y = WIDTH // 2, HEIGHT // 2
was_pinching = False
last_action = 0
last_palm_action = 0

drawing_canvas = pygame.Surface(
    (WIDTH, HEIGHT), pygame.SRCALPHA
)

previous_draw_position = None
is_erasing = False
active_action_mode = None

undo_stack = []
redo_stack = []
MAX_HISTORY = 30

status_message = "SMARTWALL READY"
status_time = 0


def show_status(message):
    global status_message, status_time
    status_message = message
    status_time = time.time()


def save_undo_snapshot():
    undo_stack.append(drawing_canvas.copy())
    if len(undo_stack) > MAX_HISTORY:
        undo_stack.pop(0)
    redo_stack.clear()


def undo_action():
    global drawing_canvas, previous_draw_position, active_action_mode

    if undo_stack:
        redo_stack.append(drawing_canvas.copy())
        drawing_canvas = undo_stack.pop()
        previous_draw_position = None
        active_action_mode = None
        show_status("UNDO SUCCESSFUL")
    else:
        show_status("NOTHING TO UNDO")


def redo_action():
    global drawing_canvas, previous_draw_position, active_action_mode

    if redo_stack:
        undo_stack.append(drawing_canvas.copy())
        drawing_canvas = redo_stack.pop()
        previous_draw_position = None
        active_action_mode = None
        show_status("REDO SUCCESSFUL")
    else:
        show_status("NOTHING TO REDO")


SAVE_FOLDER = "saved_drawings"
os.makedirs(SAVE_FOLDER, exist_ok=True)


def save_drawing():
    filename = datetime.now().strftime(
        "SmartWall_%Y%m%d_%H%M%S.png"
    )
    filepath = os.path.join(SAVE_FOLDER, filename)
    pygame.image.save(drawing_canvas, filepath)
    show_status("DRAWING SAVED: " + filename)


def clear_canvas():
    global previous_draw_position, active_action_mode

    save_undo_snapshot()
    drawing_canvas.fill((0, 0, 0, 0))
    previous_draw_position = None
    active_action_mode = None
    show_status("CANVAS CLEARED")


NOTES_FILE = "saved_notes.json"
notes = []
selected_note = None
editing_text = ""
editor_active = False


def load_notes():
    global notes

    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
            if isinstance(data, list):
                notes = [n for n in data if isinstance(n, str)]
        except (OSError, json.JSONDecodeError):
            notes = []


def save_notes_to_file():
    try:
        with open(NOTES_FILE, "w", encoding="utf-8") as file:
            json.dump(notes, file, indent=4, ensure_ascii=False)
        return True
    except OSError:
        return False


def new_note():
    global selected_note, editing_text, editor_active

    selected_note = None
    editing_text = ""
    editor_active = True
    show_status("NEW NOTE READY")


def save_current_note():
    global selected_note

    cleaned = editing_text.strip()

    if not cleaned:
        show_status("WRITE SOMETHING FIRST")
        return

    if selected_note is None:
        notes.append(cleaned)
        selected_note = len(notes) - 1
    else:
        notes[selected_note] = cleaned

    if save_notes_to_file():
        show_status("NOTE SAVED SUCCESSFULLY")
    else:
        show_status("COULD NOT SAVE NOTES")


def delete_current_note():
    global selected_note, editing_text, editor_active

    if selected_note is None:
        show_status("SELECT A NOTE FIRST")
        return

    notes.pop(selected_note)
    selected_note = None
    editing_text = ""
    editor_active = True

    if save_notes_to_file():
        show_status("NOTE DELETED")
    else:
        show_status("COULD NOT SAVE CHANGES")


load_notes()


def draw_text(text, font, color, x, y):
    surface = font.render(str(text), True, color)
    screen.blit(surface, (x, y))


def draw_wrapped_text(text, font, color, x, y, max_width,
                      line_spacing=23, max_lines=10):
    lines = []

    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current_line = ""

        for word in words:
            test = current_line + word + " "
            if font.size(test)[0] <= max_width:
                current_line = test
            else:
                if current_line:
                    lines.append(current_line.strip())
                current_line = word + " "

        lines.append(current_line.strip())

    for i, line in enumerate(lines[:max_lines]):
        draw_text(line, font, color, x, y + i * line_spacing)


def draw_button(rect, label, color=CYAN):
    pygame.draw.rect(screen, DARK, rect, border_radius=8)
    pygame.draw.rect(screen, color, rect, 2, border_radius=8)

    surface = normal_font.render(label, True, color)
    screen.blit(surface, (
        rect.centerx - surface.get_width() // 2,
        rect.centery - surface.get_height() // 2
    ))


def draw_glow_border(rect, color=PURPLE, radius=12):
    for width, alpha in ((8, 24), (5, 45)):
        glow = pygame.Surface(
            (rect.width + 16, rect.height + 16),
            pygame.SRCALPHA
        )
        local_rect = pygame.Rect(8, 8, rect.width, rect.height)

        pygame.draw.rect(
            glow, (*color, alpha), local_rect,
            width, border_radius=radius + 4
        )
        screen.blit(glow, (rect.x - 8, rect.y - 8))

    pygame.draw.rect(
        screen, color, rect, 2, border_radius=radius
    )


def draw_panel(rect, title, description, subtitle):
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    panel_color = (22, 27, 54) if hovered else DARK
    border_color = CYAN if hovered else PURPLE

    pygame.draw.rect(
        screen, panel_color, rect, border_radius=12
    )
    draw_glow_border(rect, border_color, 12)

    pygame.draw.line(
        screen, border_color,
        (rect.x + 18, rect.y + 48),
        (rect.x + rect.width - 18, rect.y + 48), 1
    )

    draw_text(title, heading_font, CYAN, rect.x + 18, rect.y + 18)
    draw_text(description, normal_font, WHITE, rect.x + 18, rect.y + 70)
    draw_text(subtitle, small_font, PURPLE, rect.x + 18, rect.y + 118)


def draw_neon_line(surface, color, start, end, size):
    pygame.draw.line(surface, (*color, 35), start, end, size * 4)
    pygame.draw.line(surface, (*color, 100), start, end, size * 2)
    pygame.draw.line(surface, (*color, 255), start, end, size)
    pygame.draw.circle(
        surface, (*color, 255), end, max(2, size // 2)
    )


def erase_line(surface, start, end):
    pygame.draw.line(
        surface, (0, 0, 0, 0), start, end, ERASER_SIZE
    )
    pygame.draw.circle(
        surface, (0, 0, 0, 0), start, ERASER_SIZE // 2
    )
    pygame.draw.circle(
        surface, (0, 0, 0, 0), end, ERASER_SIZE // 2
    )


panels = [
    (
        pygame.Rect(300, 310, 415, 160),
        "AIR DRAWING",
        "Draw using your hand",
        "NEON DRAWING ENGINE"
    ),
    (
        pygame.Rect(750, 310, 415, 160),
        "GESTURE CONTROL",
        "Navigate using gestures",
        "HAND TRACKING ENGINE"
    ),
    (
        pygame.Rect(525, 500, 415, 160),
        "QUICK NOTES",
        "Write and save your notes",
        "PERSONAL WORKSPACE"
    )
]

note_list_rect = pygame.Rect(300, 300, 315, 345)
editor_rect = pygame.Rect(640, 300, 525, 345)

new_button = pygame.Rect(300, 665, 145, 38)
save_button = pygame.Rect(640, 665, 155, 38)
delete_button = pygame.Rect(810, 665, 155, 38)
def draw_quick_notes():
    draw_text("QUICK NOTES", heading_font, CYAN, 300, 265)

    pygame.draw.rect(screen, DARK, note_list_rect, border_radius=10)
    pygame.draw.rect(
        screen, PURPLE, note_list_rect, 2, border_radius=10
    )

    draw_text("SAVED NOTES", normal_font, CYAN, 320, 315)

    if not notes:
        draw_text("No notes yet.", small_font, GREY, 320, 365)
    else:
        for i, note in enumerate(notes):
            item_rect = pygame.Rect(312, 350 + i * 48, 290, 42)

            if item_rect.bottom > 635:
                break

            color = CYAN if selected_note == i else GREY

            if selected_note == i:
                pygame.draw.rect(
                    screen, (35, 35, 75), item_rect, border_radius=6
                )

            pygame.draw.rect(
                screen, color, item_rect, 1, border_radius=6
            )

            preview = note.replace("\n", " ")
            if len(preview) > 27:
                preview = preview[:27] + "..."

            draw_text(
                preview, small_font, WHITE,
                322, item_rect.y + 13
            )

    pygame.draw.rect(screen, DARK, editor_rect, border_radius=10)
    pygame.draw.rect(
        screen,
        CYAN if editor_active else PURPLE,
        editor_rect, 2, border_radius=10
    )

    draw_text("NOTE EDITOR", normal_font, CYAN, 660, 315)
    draw_text(
        "Click here and start typing.",
        small_font, GREY, 660, 345
    )

    draw_wrapped_text(
        editing_text, normal_font, WHITE, 660, 385, 480
    )

    if editor_active:
        draw_text("EDITING...", small_font, GREEN, 1020, 315)

    draw_button(new_button, "NEW NOTE", PURPLE)
    draw_button(save_button, "SAVE NOTE", GREEN)
    draw_button(delete_button, "DELETE", PINK)

    draw_text(
        "ENTER: SAVE | SHIFT + ENTER: NEW LINE",
        small_font, GREY, 640, 710
    )


camera_toggle = pygame.Rect(600, 330, 130, 42)
cursor_toggle = pygame.Rect(600, 410, 130, 42)
brightness_bar = pygame.Rect(600, 500, 400, 12)
sensitivity_bar = pygame.Rect(600, 590, 400, 12)


def draw_slider(rect, value, minimum, maximum, label):
    pygame.draw.rect(screen, GREY, rect, border_radius=6)

    ratio = (value - minimum) / (maximum - minimum)
    fill_width = int(rect.width * ratio)

    pygame.draw.rect(
        screen, CYAN,
        (rect.x, rect.y, fill_width, rect.height),
        border_radius=6
    )

    knob_x = rect.x + fill_width
    pygame.draw.circle(screen, WHITE, (knob_x, rect.centery), 10)

    draw_text(label, normal_font, WHITE, rect.x, rect.y - 32)


def draw_settings():
    draw_text("SYSTEM SETTINGS", heading_font, CYAN, 320, 275)

    draw_text("CAMERA", normal_font, WHITE, 350, 342)
    draw_button(
        camera_toggle,
        "ON" if camera_enabled else "OFF",
        GREEN if camera_enabled else PINK
    )

    draw_text("GESTURE CURSOR", normal_font, WHITE, 350, 422)
    draw_button(
        cursor_toggle,
        "ON" if cursor_enabled else "OFF",
        GREEN if cursor_enabled else PINK
    )

    draw_slider(
        brightness_bar, brightness, 30, 100,
        "SCREEN BRIGHTNESS: " + str(brightness) + "%"
    )

    draw_slider(
        sensitivity_bar, gesture_sensitivity, 0.02, 0.10,
        "GESTURE SENSITIVITY: " + str(round(gesture_sensitivity, 3))
    )

    draw_text(
        "Higher sensitivity = easier pinch detection",
        small_font, GREY, 600, 615
    )
    draw_text(
        "Changes apply immediately.",
        small_font, PURPLE, 350, 660
    )


def update_slider(rect, mouse_x, minimum, maximum):
    ratio = (mouse_x - rect.x) / rect.width
    ratio = max(0, min(1, ratio))
    return minimum + ratio * (maximum - minimum)


running = True
print("SMARTWALL STARTED SUCCESSFULLY")

try:
    while running:
        screen.fill(BLACK)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if selected_panel != "DASHBOARD":
                        selected_panel = "DASHBOARD"
                        editor_active = False
                    else:
                        running = False

                elif selected_panel == "QUICK NOTES" and editor_active:
                    if event.key == pygame.K_RETURN:
                        if event.mod & pygame.KMOD_SHIFT:
                            editing_text += "\n"
                        else:
                            save_current_note()

                    elif event.key == pygame.K_BACKSPACE:
                        editing_text = editing_text[:-1]

                    elif event.unicode and event.unicode.isprintable():
                        if len(editing_text) < 2000:
                            editing_text += event.unicode

                elif selected_panel == "AIR DRAWING":
                    if event.key == pygame.K_c:
                        clear_canvas()
                    elif event.key == pygame.K_z:
                        undo_action()
                    elif event.key == pygame.K_y:
                        redo_action()
                    elif event.key == pygame.K_s:
                        save_drawing()
                    elif event.key == pygame.K_1:
                        brush_color = CYAN
                    elif event.key == pygame.K_2:
                        brush_color = PURPLE
                    elif event.key == pygame.K_3:
                        brush_color = PINK
                    elif event.key == pygame.K_4:
                        brush_color = GREEN
                    elif event.key == pygame.K_5:
                        brush_size = BRUSH_SIZES[5]
                    elif event.key == pygame.K_6:
                        brush_size = BRUSH_SIZES[6]
                    elif event.key == pygame.K_7:
                        brush_size = BRUSH_SIZES[7]

            elif event.type == pygame.MOUSEBUTTONDOWN:
                mx, my = event.pos

                if 35 <= mx <= 275 and 185 <= my <= 435:
                    nav_index = (my - 185) // 50
                    destinations = [
                        "DASHBOARD",
                        "AIR DRAWING",
                        "GESTURE CONTROL",
                        "QUICK NOTES",
                        "SETTINGS"
                    ]

                    if 0 <= nav_index < len(destinations):
                        selected_panel = destinations[nav_index]
                        editor_active = False
                        previous_draw_position = None
                        active_action_mode = None

                if selected_panel == "DASHBOARD":
                    for rect, title, description, subtitle in panels:
                        if rect.collidepoint(mx, my):
                            selected_panel = title
                            break

                elif selected_panel == "QUICK NOTES":
                    if new_button.collidepoint(mx, my):
                        new_note()
                    elif save_button.collidepoint(mx, my):
                        save_current_note()
                    elif delete_button.collidepoint(mx, my):
                        delete_current_note()
                    elif editor_rect.collidepoint(mx, my):
                        editor_active = True
                    elif note_list_rect.collidepoint(mx, my):
                        note_index = (my - 350) // 48
                        if 0 <= note_index < len(notes):
                            selected_note = note_index
                            editing_text = notes[note_index]
                            editor_active = False

                elif selected_panel == "SETTINGS":
                    if camera_toggle.collidepoint(mx, my):
                        camera_enabled = not camera_enabled
                        gesture = None
                        was_pinching = False
                        show_status(
                            "CAMERA ON" if camera_enabled else "CAMERA OFF"
                        )

                    elif cursor_toggle.collidepoint(mx, my):
                        cursor_enabled = not cursor_enabled
                        show_status(
                            "CURSOR ON" if cursor_enabled else "CURSOR OFF"
                        )

                    elif brightness_bar.inflate(0, 30).collidepoint(mx, my):
                        brightness = int(
                            update_slider(brightness_bar, mx, 30, 100)
                        )
                        show_status("BRIGHTNESS UPDATED")

                    elif sensitivity_bar.inflate(0, 30).collidepoint(mx, my):
                        gesture_sensitivity = update_slider(
                            sensitivity_bar, mx, 0.02, 0.10
                        )
                        gesture_controller.set_sensitivity(
                            gesture_sensitivity
                        )
                        was_pinching = False
                        show_status("SENSITIVITY UPDATED")

            elif event.type == pygame.MOUSEMOTION:
                if event.buttons[0] and selected_panel == "SETTINGS":
                    mx, my = event.pos

                    if brightness_bar.inflate(0, 30).collidepoint(mx, my):
                        brightness = int(
                            update_slider(brightness_bar, mx, 30, 100)
                        )

                    elif sensitivity_bar.inflate(0, 30).collidepoint(mx, my):
                        gesture_sensitivity = update_slider(
                            sensitivity_bar, mx, 0.02, 0.10
                        )
                        gesture_controller.set_sensitivity(
                            gesture_sensitivity
                        )
                        was_pinching = False

        if not running:
            break

        success = False
        gesture = None

        if camera_enabled:
            success, frame = camera.read()
            if success:
                frame = cv2.flip(frame, 1)
                gesture = gesture_controller.detect(frame)

        is_erasing = False

        if gesture:
            cursor_x = int(gesture["x"] * WIDTH)
            cursor_y = int(gesture["y"] * HEIGHT)
            current_time = time.time()

            if gesture["pinch"] and not was_pinching:
                if current_time - last_action > 0.5:
                    if selected_panel == "DASHBOARD":
                        for rect, title, description, subtitle in panels:
                            if rect.collidepoint(cursor_x, cursor_y):
                                selected_panel = title
                                editor_active = False
                                previous_draw_position = None
                                active_action_mode = None
                                print("Selected:", title)
                                break
                    last_action = current_time

            was_pinching = gesture["pinch"]

            if selected_panel == "AIR DRAWING":
                current_mode = None

                if gesture.get("erase", False) and not gesture["pinch"]:
                    current_mode = "ERASE"
                    is_erasing = True
                elif gesture.get("draw", False) and not gesture["pinch"]:
                    current_mode = "DRAW"

                if current_mode is not None:
                    if current_mode != active_action_mode:
                        save_undo_snapshot()
                        active_action_mode = current_mode
                        previous_draw_position = None

                    current_position = (cursor_x, cursor_y)

                    if previous_draw_position is not None:
                        if current_mode == "ERASE":
                            erase_line(
                                drawing_canvas,
                                previous_draw_position,
                                current_position
                            )
                        else:
                            draw_neon_line(
                                drawing_canvas,
                                brush_color,
                                previous_draw_position,
                                current_position,
                                brush_size
                            )

                    previous_draw_position = current_position
                else:
                    previous_draw_position = None
                    active_action_mode = None
            else:
                previous_draw_position = None
                active_action_mode = None

            if (
                selected_panel != "AIR DRAWING"
                and gesture["open_palm"]
            ):
                if current_time - last_palm_action > 1.5:
                    selected_panel = "DASHBOARD"
                    editor_active = False
                    last_palm_action = current_time

        else:
            was_pinching = False
            previous_draw_position = None
            active_action_mode = None
            # AIR DRAWING SCREEN
        if selected_panel == "AIR DRAWING":
            screen.blit(drawing_canvas, (0, 0))

            draw_text(
                "NEON DRAWING STUDIO",
                heading_font, CYAN, 300, 35
            )
            draw_text(
                "INDEX: DRAW | TWO FINGERS: ERASE",
                small_font, WHITE, 300, 75
            )
            draw_text("COLOURS:", normal_font, WHITE, 300, 120)

            palette = [
                (420, "CYAN", "1"),
                (530, "PURPLE", "2"),
                (660, "PINK", "3"),
                (770, "GREEN", "4")
            ]

            for x, name, key in palette:
                color = NEON_COLORS[name]
                pygame.draw.circle(screen, color, (x, 128), 9)
                draw_text(
                    key + ": " + name,
                    small_font, color, x + 15, 120
                )

            draw_text("BRUSH SIZE:", normal_font, WHITE, 300, 165)

            sizes = [
                (450, "THIN", "5", 3),
                (560, "MEDIUM", "6", 6),
                (700, "THICK", "7", 12)
            ]

            for x, name, key, size in sizes:
                color = CYAN if brush_size == size else GREY
                pygame.draw.circle(
                    screen, brush_color, (x, 175), max(2, size)
                )
                draw_text(
                    key + ": " + name,
                    small_font, color, x + 20, 168
                )

            current_color = next(
                name for name, color in NEON_COLORS.items()
                if color == brush_color
            )

            current_size = {
                3: "THIN",
                6: "MEDIUM",
                12: "THICK"
            }[brush_size]

            draw_text(
                "ACTIVE: " + current_color + " | " + current_size,
                small_font, brush_color, 300, 210
            )

            draw_text(
                "MODE: ERASER ACTIVE" if is_erasing else "MODE: NEON DRAWING",
                small_font,
                PINK if is_erasing else CYAN,
                820, 210
            )

        elif selected_panel == "QUICK NOTES":
            draw_quick_notes()

        elif selected_panel == "SETTINGS":
            draw_settings()

        elif selected_panel == "GESTURE CONTROL":
            draw_text(
                "GESTURE CONTROL",
                heading_font, CYAN, 320, 300
            )
            draw_text(
                "HAND TRACKING STATUS",
                normal_font, WHITE, 320, 350
            )
            draw_text(
                "HAND DETECTED" if gesture else "WAITING FOR HAND",
                normal_font,
                GREEN if gesture else GREY,
                320, 395
            )

        # HEADER
        draw_text("SMARTWALL", title_font, CYAN, 35, 25)
        draw_text(
            "CYBERPUNK GESTURE CONTROL",
            small_font, PURPLE, 38, 65
        )

        pygame.draw.line(
            screen, PURPLE, (35, 95), (1165, 95), 2
        )

        now = datetime.now()

        draw_text(
            now.strftime("%I:%M:%S %p"),
            title_font, WHITE, 870, 25
        )
        draw_text(
            now.strftime("%A, %d %B %Y"),
            small_font, GREY, 875, 65
        )

        # POLISHED NAVIGATION
        nav_rect = pygame.Rect(35, 120, 240, 570)

        pygame.draw.rect(
            screen, DARK, nav_rect, border_radius=12
        )
        draw_glow_border(nav_rect, PURPLE, 12)

        draw_text(
            "NAVIGATION",
            heading_font, CYAN, 55, 145
        )

        navigation = [
            "01 DASHBOARD",
            "02 AIR DRAWING",
            "03 GESTURE CONTROL",
            "04 QUICK NOTES",
            "05 SETTINGS"
        ]

        destinations = [
            "DASHBOARD",
            "AIR DRAWING",
            "GESTURE CONTROL",
            "QUICK NOTES",
            "SETTINGS"
        ]

        for i, item in enumerate(navigation):
            item_rect = pygame.Rect(47, 185 + i * 50, 215, 36)

            is_active = selected_panel == destinations[i]
            is_hovered = item_rect.collidepoint(
                pygame.mouse.get_pos()
            )

            if is_active or is_hovered:
                fill_color = (
                    (35, 35, 72) if is_active else (24, 29, 55)
                )

                pygame.draw.rect(
                    screen, fill_color,
                    item_rect, border_radius=7
                )

                pygame.draw.rect(
                    screen,
                    CYAN if is_active else PURPLE,
                    item_rect, 1, border_radius=7
                )

                if is_active:
                    pygame.draw.rect(
                        screen, CYAN,
                        (47, item_rect.y + 5, 3, 26),
                        border_radius=2
                    )

            draw_text(
                item, normal_font,
                CYAN if is_active else WHITE,
                58, 195 + i * 50
            )

        # POLISHED SYSTEM STATUS
        status_rect = pygame.Rect(300, 120, 865, 130)

        pygame.draw.rect(
            screen, DARK, status_rect, border_radius=12
        )
        draw_glow_border(status_rect, PURPLE, 12)

        draw_text(
            "SYSTEM STATUS",
            heading_font, CYAN, 320, 140
        )

        camera_label = (
            "CAMERA: READY" if success else
            ("CAMERA: OFF" if not camera_enabled else "CAMERA: WAITING")
        )

        camera_color = (
            GREEN if success else
            (PINK if not camera_enabled else GREY)
        )

        ai_label = (
            "AI ENGINE: READY" if gesture else "AI ENGINE: WAITING"
        )
        ai_color = GREEN if gesture else GREY

        for dot_x, dot_color in (
            (325, GREEN),
            (570, camera_color),
            (830, ai_color)
        ):
            pygame.draw.circle(
                screen, dot_color, (dot_x, 200), 5
            )

        draw_text(
            "SYSTEM: ONLINE", normal_font, GREEN, 340, 190
        )
        draw_text(
            camera_label, normal_font, camera_color, 585, 190
        )
        draw_text(
            ai_label, normal_font, ai_color, 845, 190
        )

        # DASHBOARD CARDS
        if selected_panel == "DASHBOARD":
            for rect, title, description, subtitle in panels:
                draw_panel(
                    rect, title, description, subtitle
                )

        # BRIGHTNESS OVERLAY
        if brightness < 100:
            darkness = int((100 - brightness) * 2.55)

            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(darkness)

            screen.blit(overlay, (0, 0))

        # FOOTER
        draw_text(
            "SELECTED: " + selected_panel,
            normal_font, CYAN, 300, 680
        )

        if selected_panel == "AIR DRAWING":
            draw_text(
                "Z: UNDO | Y: REDO | S: SAVE | C: CLEAR",
                small_font, GREY, 650, 690
            )

        if time.time() - status_time < 3:
            draw_text(
                status_message,
                small_font, GREEN, 650, 718
            )
        else:
            draw_text(
                "PINCH: SELECT | OPEN PALM: HOME | ESC: BACK",
                small_font, GREY, 650, 718
            )

        # VIRTUAL CURSOR
        if gesture and cursor_enabled:
            cursor_color = (
                PINK if is_erasing
                else brush_color if selected_panel == "AIR DRAWING"
                else CYAN
            )

            pygame.draw.circle(
                screen,
                cursor_color,
                (cursor_x, cursor_y),
                13,
                2
            )

            pygame.draw.circle(
                screen, PURPLE,
                (cursor_x, cursor_y), 5
            )

        pygame.display.flip()
        clock.tick(30)

finally:
    print("SMARTWALL: CLEANING UP")

    camera.release()
    gesture_controller.close()
    pygame.quit()

    print("SMARTWALL: STOPPED")
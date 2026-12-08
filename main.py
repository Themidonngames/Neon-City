"""Neon City entry point."""

import sys
from pathlib import Path
from time import perf_counter

try:
    import pygame as pg
except ImportError:
    print('Pygame не установлен. Выполните: python -m pip install -r requirements.txt')
    sys.exit(1)

from neon.audio import Audio, RATE
from neon.model import Input
from neon.contracts import Game
from neon.performance import FrameStats
from neon.view_v6 import SIZE, View


def viewport(window):
    width, height = window.get_size()
    scale = min(width/SIZE[0], height/SIZE[1])
    size = (max(1, int(SIZE[0]*scale)), max(1, int(SIZE[1]*scale)))
    return size, ((width-size[0])//2, (height-size[1])//2), scale


def main():
    pg.mixer.pre_init(RATE, -16, 1, 512)
    pg.init()
    window = pg.display.set_mode(SIZE, pg.RESIZABLE)
    pg.display.set_caption('NEON CITY | Ghost Protocol | Alpha 0.6')
    clock = pg.time.Clock()
    audio = Audio()
    view = View()
    game = Game()
    mode = 'title'
    running = True
    last_fps_update = 0
    stats = FrameStats()
    previous_start = None
    previous_work = None
    while running:
        wait_start = perf_counter()
        clock.tick(60)
        frame_start = perf_counter()
        interval = (frame_start - previous_start
                    if previous_start is not None else 1 / 60)
        if previous_work is not None:
            update, render, present, shake = previous_work
            stats.record(interval, update, render, present,
                         frame_start - wait_start, shake)
        previous_start = frame_start
        previous_work = None
        dt = min(interval, .05)
        dash = False
        story_action = False
        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False
            elif event.type == pg.WINDOWFOCUSLOST and mode == 'playing':
                game.close_dialogue()
                mode = 'paused'
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_m:
                    audio.toggle()
                if event.key == pg.K_F4:
                    view.shake_enabled = not view.shake_enabled
                if game.dialogue is not None:
                    if event.key == pg.K_ESCAPE:
                        game.close_dialogue()
                        story_action = True
                    elif event.key in (pg.K_1, pg.K_2, pg.K_3,
                                      pg.K_KP1, pg.K_KP2, pg.K_KP3):
                        choices = {pg.K_1: 0, pg.K_2: 1, pg.K_3: 2,
                                   pg.K_KP1: 0, pg.K_KP2: 1, pg.K_KP3: 2}
                        if game.choose(choices[event.key]):
                            audio.play(game.events)
                            story_action = True
                    continue
                if mode == 'map':
                    if event.key in (pg.K_TAB, pg.K_ESCAPE):
                        mode = 'playing'
                        story_action = True
                    continue
                if event.key == pg.K_TAB and mode == 'playing':
                    game.events.clear()
                    view.shake = 0.0
                    mode = 'map'
                    continue
                if event.key == pg.K_h and mode == 'playing':
                    if game.use_medpack():
                        audio.play(game.events)
                    continue
                if event.key == pg.K_e and mode == 'playing':
                    if game.interact_story():
                        audio.play(game.events)
                        story_action = True
                        continue
                if event.key == pg.K_ESCAPE:
                    if mode == 'playing':
                        mode = 'paused'
                    elif mode == 'paused':
                        mode = 'playing'
                    else:
                        mode = 'title'
                elif event.key == pg.K_RETURN:
                    if mode in ('title', 'dead', 'won'):
                        game = Game()
                        mode = 'playing'
                    elif mode == 'paused':
                        mode = 'playing'
                elif event.key == pg.K_q and mode in ('paused', 'dead', 'won'):
                    game = Game()
                    mode = 'title'
                elif event.key in (pg.K_LSHIFT, pg.K_RSHIFT):
                    dash = True
        if not running:
            break
        size, offset, scale = viewport(window)
        mx, my = pg.mouse.get_pos()
        mouse = (int((mx-offset[0])/scale), int((my-offset[1])/scale))
        inside = 0 <= mouse[0] < SIZE[0] and 0 <= mouse[1] < SIZE[1]
        was_playing = (mode == 'playing' and game.dialogue is None
                       and not story_action)
        shake_on = view.shake_enabled
        if was_playing:
            keys = pg.key.get_pressed()
            controls = Input(
                dx=int(keys[pg.K_d] or keys[pg.K_RIGHT])
                - int(keys[pg.K_a] or keys[pg.K_LEFT]),
                dy=int(keys[pg.K_s] or keys[pg.K_DOWN])
                - int(keys[pg.K_w] or keys[pg.K_UP]),
                aim=(mouse[0]+view.camera[0], mouse[1]+view.camera[1]),
                shoot=inside and pg.mouse.get_pressed()[0],
                interact=keys[pg.K_e], dash=dash, reload=keys[pg.K_r],
            )
            game.update(dt, controls)
            audio.play(game.events)
            if game.status != 'playing':
                mode = game.status
        pg.mouse.set_visible(
            mode != 'playing' or game.dialogue is not None or not inside
        )
        render_start = perf_counter()
        frame = view.draw(game, dt, mode, audio.muted, mouse)
        window.fill((4, 6, 12))
        if size == SIZE:
            window.blit(frame, offset)
        else:
            window.blit(pg.transform.smoothscale(frame, size), offset)
        present_start = perf_counter()
        pg.display.flip()
        present_end = perf_counter()
        if was_playing:
            previous_work = (render_start - frame_start,
                             present_start - render_start,
                             present_end - present_start, shake_on)
        now = pg.time.get_ticks()
        if now - last_fps_update >= 1000:
            fps = clock.get_fps()
            _, p99, peak = stats.summary()
            shake = 'ON' if view.shake_enabled else 'OFF'
            pg.display.set_caption(
                f'NEON CITY | Alpha 0.6 | FPS: {fps:.1f} | '
                f'P99: {p99:.1f} ms | MAX: {peak:.1f} ms | SHAKE: {shake}'
            )
            last_fps_update = now
    try:
        stats.save(Path(__file__).with_name('performance_log.txt'))
    except OSError as error:
        print(f'Не удалось сохранить диагностику: {error}')
    pg.quit()


if __name__ == '__main__':
    main()

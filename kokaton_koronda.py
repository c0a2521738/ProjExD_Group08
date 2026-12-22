"""
こうかとんがころんだ（見下ろし型）
矢印キーで左のスタートから右へ歩き，右端にいる鬼のこうかとんに触れればクリア
鬼が振り向いている間に動くとゲームオーバー
"""
import os
import random
import sys

import pygame as pg


WIDTH, HEIGHT = 1200, 700  # 画面の幅と高さ
FPS = 60
FIELD = pg.Rect(20, 180, 1160, 430)  # 歩ける範囲
SPEED = 2  # 1フレームに進む距離
DELTA = {  # 押下キーと移動の向き
    pg.K_UP: (0, -1),
    pg.K_DOWN: (0, 1),
    pg.K_LEFT: (-1, 0),
    pg.K_RIGHT: (1, 0),
}
WORDS = "こうかとんがころんだ"
STUDY_TIME = (3.5, 6.0)  # 背を向けている秒数の最小と最大
NOTICE_TIME = 1.0  # 気づきかけの秒数
LOOK_TIME = 2.0  # 振り向いている秒数
TIME_LIMIT = 30       # 制限時間
MAX_SCORE = 1000      # 最高得点
PERFECT_TIME = 5      # 最高得点を獲得できる時間
WHITE = (255, 255, 255)
NAVY = (30, 40, 90)
RED = (220, 40, 40)
YELLOW = (240, 180, 0)
GREEN = (50, 170, 70)
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def calculate_score(elapsed_time: float) -> int:
    """
    クリアタイムから得点を計算する
    引数 elapsed_time：クリアまでにかかった時間
    戻り値：得点
    """
    score = MAX_SCORE * (TIME_LIMIT - elapsed_time) / (
        TIME_LIMIT - PERFECT_TIME
    )
    return max(0, min(MAX_SCORE, int(score)))



def load_image(number: int, scale: float, flip: bool = False) -> pg.Surface:
    """
    こうかとんの画像を読み込む
    引数1 number：画像の番号
    引数2 scale：拡大率
    引数3 flip：Trueなら左右を反転する
    戻り値：画像Surface
    """
    image = pg.image.load(f"img/{number}.png").convert_alpha()
    image = pg.transform.rotozoom(image, 0, scale)
    return pg.transform.flip(image, flip, False)


def draw_text(screen: pg.Surface, text: str, size: int,
              color: tuple[int, int, int], center: tuple[int, int]) -> None:
    """
    白い縁を付けた日本語の文字を描く
    引数1 screen：画面Surface
    引数2 text：文字列
    引数3 size：文字の大きさ
    引数4 color：文字の色
    引数5 center：中心の座標
    """
    font = pg.font.SysFont("meiryo,msgothic", size, bold=True)
    edge = font.render(text, True, WHITE)
    rect = edge.get_rect(center=center)
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        screen.blit(edge, rect.move(dx, dy))
    screen.blit(font.render(text, True, color), rect)


def draw_tree(screen: pg.Surface, x: int, y: int, radius: int) -> None:
    """
    上から見た木を描く
    引数1 screen：背景Surface
    引数2 x：中心のx座標
    引数3 y：中心のy座標
    引数4 radius：葉の半径
    """
    pg.draw.circle(screen, (50, 90, 40), (x + 8, y + 10), radius)  # 影
    pg.draw.circle(screen, (40, 120, 55), (x, y), radius)
    pg.draw.circle(screen, (65, 150, 65), (x - 8, y - 8), radius * 2 // 3)
    pg.draw.circle(screen, (105, 180, 80), (x - 12, y - 14), radius // 3)


def draw_plants(screen: pg.Surface, rand: random.Random,
                path: pg.Rect) -> None:
    """
    道の外の芝に，草と花を散らして描く
    引数1 screen：背景Surface
    引数2 rand：乱数
    引数3 path：草や花を置かない道
    """
    area = FIELD.inflate(-16, -20)
    for _ in range(220):  # 草
        x = rand.randrange(area.left, area.right)
        y = rand.randrange(area.top, area.bottom)
        if not path.collidepoint(x, y):
            for dx in (-4, 0, 4):
                pg.draw.line(screen, (90, 145, 60), (x, y), (x + dx, y - 8), 2)

    colors = [(255, 255, 255), (255, 190, 210), (255, 230, 90),
              (180, 170, 255)]
    for _ in range(90):  # 花
        x = rand.randrange(area.left, area.right)
        y = rand.randrange(area.top, area.bottom)
        if not path.collidepoint(x, y):
            color = rand.choice(colors)
            for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)):
                pg.draw.circle(screen, color, (x + dx, y + dy), 3)
            pg.draw.circle(screen, (240, 160, 30), (x, y), 2)


def draw_fence(screen: pg.Surface) -> None:
    """
    歩ける範囲の上下に柵を描く
    引数 screen：背景Surface
    """
    for y in (FIELD.top, FIELD.bottom):
        pg.draw.line(screen, (150, 100, 55), (FIELD.left, y),
                     (FIELD.right, y), 6)
        for x in range(FIELD.left, FIELD.right + 1, 58):
            pg.draw.rect(screen, (120, 75, 40), (x - 4, y - 10, 9, 20))


def make_field() -> pg.Surface:
    """
    上から見た公園の背景を描く
    戻り値：背景のSurface
    """
    rand = random.Random(0)  # 毎回同じ配置にする
    field = pg.Surface((WIDTH, HEIGHT))
    field.fill((105, 160, 70))
    for i, x in enumerate(range(FIELD.left, FIELD.right, 80)):  # 芝の縞
        color = (150, 200, 90) if i % 2 == 0 else (138, 190, 82)
        width = min(80, FIELD.right - x)
        field.fill(color, (x, FIELD.top, width, FIELD.height))

    path = pg.Rect(FIELD.left, FIELD.centery - 55, FIELD.width, 110)
    field.fill((214, 186, 132), path)  # 土の道
    for _ in range(500):  # 道の小石
        pos = (rand.randrange(path.left, path.right),
               rand.randrange(path.top, path.bottom))
        pg.draw.circle(field, (185, 155, 105), pos, rand.randint(1, 3))
    draw_plants(field, rand, path)

    for x in range(FIELD.left + 10, FIELD.right, 70):  # 奥の並木
        draw_tree(field, x, FIELD.top - 40 + rand.randint(-8, 8),
                  rand.randint(32, 40))
    pg.draw.ellipse(field, (190, 180, 150), (430, 626, 250, 66))  # 池の縁
    pg.draw.ellipse(field, (80, 170, 215), (440, 632, 230, 54))
    for x in (40, 110, 190, 300, 360, 760, 840, 970, 1060, 1150):  # 植え込み
        draw_tree(field, x, 655 + rand.randint(-5, 10), rand.randint(20, 30))

    for y in range(FIELD.top, FIELD.bottom, 30):  # スタートの線
        field.fill(WHITE, (FIELD.left + 90, y, 8, 18))
    draw_fence(field)
    return field


class Player(pg.sprite.Sprite):
    """
    鬼に忍び寄るこうかとん
    """
    def __init__(self) -> None:
        """
        左のスタート位置に置く
        """
        super().__init__()
        right = load_image(5, 1.4, True)
        self.images = {1: right, -1: load_image(5, 1.4)}  # 右向きと左向き
        self.image = right
        self.rect = self.image.get_rect(midleft=(FIELD.left + 10,
                                                 FIELD.centery))

    def walk(self, dx: int, dy: int) -> None:
        """
        柵の内側を歩く
        引数1 dx：左なら-1，右なら1
        引数2 dy：上なら-1，下なら1
        """
        if dx:
            self.image = self.images[dx]
        self.rect.move_ip(dx * SPEED, dy * SPEED)
        self.rect.clamp_ip(FIELD)


class Oni(pg.sprite.Sprite):
    """
    右端にいて，ときどき振り向く鬼のこうかとん
    状態はstudy（背を向けて勉強中），notice（気づきかけ），look（振り向き）
    """
    def __init__(self) -> None:
        """
        画像を読み込み，勉強中の状態にする
        """
        super().__init__()
        self.images = {
            "study": load_image(1, 2.6, True),
            "notice": load_image(0, 2.6, True),
            "look": load_image(2, 2.6, True),  # 2.pngは元が右向き
        }
        self.change("study")

    def change(self, state: str) -> None:
        """
        状態と画像を切り替え，続くフレーム数を決める
        引数 state：次の状態
        """
        seconds = {
            "study": random.uniform(*STUDY_TIME),
            "notice": NOTICE_TIME,
            "look": LOOK_TIME,
        }
        self.state = state
        self.length = int(seconds[state] * FPS)
        self.tmr = 0
        self.image = self.images[state]
        self.rect = self.image.get_rect(midright=(FIELD.right - 10,
                                                  FIELD.centery))

    def update(self) -> None:
        """
        時間が来たら次の状態へ移る
        """
        self.tmr += 1
        if self.tmr >= self.length:
            next_state = {"study": "notice", "notice": "look", "look": "study"}
            self.change(next_state[self.state])

    def seconds_left(self) -> float:
        """
        振り向くまでの秒数を返す。振り向いている間は向き直るまでの秒数
        戻り値：残りの秒数
        """
        left = (self.length - self.tmr) / FPS
        if self.state == "study":
            left += NOTICE_TIME
        return left

    def call(self) -> str:
        """
        画面に出すかけ声を返す。振り向くまで1文字ずつ増える
        戻り値：かけ声の文字列
        """
        if self.state == "look":
            return WORDS + "！"
        if self.state == "notice":
            return WORDS[:-1]
        return WORDS[:(len(WORDS) - 2) * self.tmr // self.length + 1]


class Gauge:
    """
    鬼が振り向くまでの時間を表すゲージ
    """
    def __init__(self) -> None:
        """
        ゲージの位置を決める
        """
        self.rect = pg.Rect(0, 0, 420, 24)
        self.rect.center = (WIDTH // 2, 90)

    def draw(self, screen: pg.Surface, oni: Oni) -> None:
        """
        残り時間をバーの長さと秒数で描く
        引数1 screen：画面Surface
        引数2 oni：鬼
        """
        left = oni.seconds_left()
        if oni.state == "look":
            ratio, color = left / LOOK_TIME, RED
            label = f"見ている！ あと{left:.1f}秒"
        else:
            ratio = left / (STUDY_TIME[1] + NOTICE_TIME)
            color = GREEN if left > 2.5 else YELLOW if left > 1 else RED
            label = f"振り向くまで {left:.1f}秒"
        pg.draw.rect(screen, WHITE, self.rect.inflate(8, 8), border_radius=16)
        pg.draw.rect(screen, (80, 90, 110), self.rect, border_radius=12)
        bar = self.rect.copy()
        bar.width = int(self.rect.width * min(ratio, 1))
        pg.draw.rect(screen, color, bar, border_radius=12)
        draw_text(screen, label, 22, NAVY, (WIDTH // 2, 130))


class Item(pg.sprite.Sprite):
    """
    マップに置くものの親クラス
    増やすときは，子クラスでimageとrectを作り，make_itemsに追加する
    """
    def touch(self, player: Player) -> None:
        """
        自分が触れている間に呼ばれる
        引数 player：自分
        """


    def protects(self, player: Player) -> bool:
        """
        鬼から隠してくれるかを返す
        引数 player：自分
        戻り値：隠せるならTrue
        """
        return False


def make_items() -> list[Item]:
    """
    マップに置くものを並べる
    戻り値：マップに置くもののリスト
    """
    return []

def play(screen: pg.Surface, clock: pg.time.Clock) -> tuple[bool, float]:
    """
    1回分のゲームを実行する
    引数1 screen：画面Surface
    引数2 clock：時間管理用のClock
    戻り値：鬼に触れたらTrue，見つかったらFalse
    """
    bg = make_field()
    shade = pg.Surface(FIELD.size, pg.SRCALPHA)  # 見られている間の赤色
    shade.fill((220, 40, 40, 50))
    player = Player()
    oni = Oni()
    gauge = Gauge()
    items = pg.sprite.Group(make_items())
    start_time = pg.time.get_ticks() #クリアタイム表示

    while True:
        # ゲーム開始からの経過時間を計算する（ミリ秒から秒に変換）
        elapsed_time = (pg.time.get_ticks() - start_time) / 1000

        # 制限時間の30秒を超えた場合、ゲームオーバーにする
        if elapsed_time >= TIME_LIMIT:
            return False, elapsed_time
        for event in pg.event.get():
            if event.type == pg.QUIT:
                pg.quit()
                sys.exit()

        oni.update()
        key_lst = pg.key.get_pressed()
        dx, dy = 0, 0
        for key, (x, y) in DELTA.items():
            if key_lst[key]:
                dx += x
                dy += y
        caught = False
        if dx or dy:
            hidden = any(item.protects(player) for item in items)
            if oni.state == "look" and not hidden:
                caught = True
            else:
                player.walk(dx, dy)
        for item in pg.sprite.spritecollide(player, items, False):
            item.touch(player)

        elapsed_time = (pg.time.get_ticks() - start_time) / 1000

        # 背景画像を画面に描画する
        screen.blit(bg, (0, 0))

        # 鬼が振り向いているとき、画面を暗くする
        if oni.state == "look":
            screen.blit(shade, FIELD)

        # アイテムを画面に描画する
        items.draw(screen)

        # プレイヤーと鬼のキャラクターを描画する
        screen.blit(player.image, player.rect)
        screen.blit(oni.image, oni.rect)

        # 鬼の状態によって掛け声の文字色を変更する
        color = RED if oni.state == "look" else NAVY

        # 鬼の掛け声を画面上部に表示する
        draw_text(screen, oni.call(), 44, color, (WIDTH // 2, 38))

        # プレイヤーの経過時間を表示する
        draw_text(screen, f"TIME: {elapsed_time:.1f}秒",
                28, NAVY, (WIDTH - 120, 40))

        # 画面を更新する
        pg.display.update()

        if caught:
            return False, elapsed_time
        if player.rect.colliderect(oni.rect.inflate(-40, -40)):
            return True, elapsed_time
        clock.tick(FPS)


def show_result(screen: pg.Surface, clear: bool,
                elapsed_time: float) -> None:
    """
    勝敗、クリアタイム、得点を表示する
    """
    panel = pg.Rect(0, 0, 600, 460)
    panel.center = (WIDTH // 2, HEIGHT // 2)

    pg.draw.rect(screen, (255, 250, 230), panel, border_radius=24)
    pg.draw.rect(screen, NAVY, panel, 6, border_radius=24)

    if clear:
        score = calculate_score(elapsed_time)

        draw_text(screen, "GAME CLEAR!", 52, GREEN,
                  (panel.centerx, panel.top + 65))

        draw_text(screen, f"クリアタイム: {elapsed_time:.2f}秒",
                  32, NAVY, (panel.centerx, panel.top + 160))

        draw_text(screen, f"SCORE: {score} / {MAX_SCORE}",
                  40, RED, (panel.centerx, panel.top + 230))

        image = load_image(6, 3.2)

    else:
        draw_text(screen, "GAME OVER!", 52, RED,
                  (panel.centerx, panel.top + 65))

        draw_text(screen, "30秒以内にゴールできませんでした",
                  26, NAVY, (panel.centerx, panel.top + 160))

        draw_text(screen, f"プレイ時間: {elapsed_time:.2f}秒",
                  32, NAVY, (panel.centerx, panel.top + 230))

        image = load_image(8, 3.2)

    screen.blit(image, image.get_rect(
        center=(panel.centerx, panel.top + 350)
    ))

    pg.display.update()
    pg.time.wait(4000)


def main() -> None:
    """
    画面を準備してゲームを実行する
    """
    pg.display.set_caption("こうかとんがころんだ")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    # ゲームを実行し、クリア結果と経過時間を取得する
    clear, elapsed_time = play(screen, pg.time.Clock())
    show_result(screen, clear, elapsed_time)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()

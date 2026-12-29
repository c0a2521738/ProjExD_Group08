import os
import random
import sys
import time

import pygame as pg


WIDTH = 1200  # ゲームウィンドウの幅
HEIGHT = 700  # ゲームウィンドウの高さ
FIELD = pg.Rect(20, 180, 1160, 430)  # こうかとんが歩ける範囲
os.chdir(os.path.dirname(os.path.abspath(__file__)))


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
    edge = font.render(text, True, (255, 255, 255))
    rect = edge.get_rect(center=center)
    for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
        screen.blit(edge, rect.move(dx, dy))
    screen.blit(font.render(text, True, color), rect)


class Field:
    """
    背景の公園に関するクラス
    """
    def __init__(self):
        """
        公園を描いた背景Surfaceを生成する
        """
        rand = random.Random(0)  # 毎回同じ配置にする
        self.image = pg.Surface((WIDTH, HEIGHT))
        self.image.fill((105, 160, 70))
        for i, x in enumerate(range(FIELD.left, FIELD.right, 80)):  # 芝の縞
            color = (150, 200, 90) if i % 2 == 0 else (138, 190, 82)
            width = min(80, FIELD.right - x)
            self.image.fill(color, (x, FIELD.top, width, FIELD.height))

        path = pg.Rect(FIELD.left, FIELD.centery - 55, FIELD.width, 110)
        self.image.fill((214, 186, 132), path)  # 土の道
        for _ in range(500):  # 道の小石
            pos = (rand.randrange(path.left, path.right),
                   rand.randrange(path.top, path.bottom))
            pg.draw.circle(self.image, (185, 155, 105), pos,
                           rand.randint(1, 3))

        area = FIELD.inflate(-16, -20)
        for _ in range(220):  # 草
            x = rand.randrange(area.left, area.right)
            y = rand.randrange(area.top, area.bottom)
            if not path.collidepoint(x, y):
                for dx in (-4, 0, 4):
                    pg.draw.line(self.image, (90, 145, 60), (x, y),
                                 (x + dx, y - 8), 2)

        colors = [(255, 255, 255), (255, 190, 210), (255, 230, 90),
                  (180, 170, 255)]
        for _ in range(90):  # 花
            x = rand.randrange(area.left, area.right)
            y = rand.randrange(area.top, area.bottom)
            if not path.collidepoint(x, y):
                color = rand.choice(colors)
                for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)):
                    pg.draw.circle(self.image, color, (x + dx, y + dy), 3)
                pg.draw.circle(self.image, (240, 160, 30), (x, y), 2)

        for x in range(FIELD.left + 10, FIELD.right, 70):  # 奥の並木
            self.draw_tree(x, FIELD.top - 40 + rand.randint(-8, 8),
                           rand.randint(32, 40))
        pg.draw.ellipse(self.image, (190, 180, 150), (430, 626, 250, 66))  # 池
        pg.draw.ellipse(self.image, (80, 170, 215), (440, 632, 230, 54))
        for x in (40, 110, 190, 300, 360, 760, 840, 970, 1060, 1150):  # 植え込み
            self.draw_tree(x, 655 + rand.randint(-5, 10), rand.randint(20, 30))

        for y in range(FIELD.top, FIELD.bottom, 30):  # スタートの線
            self.image.fill((255, 255, 255), (FIELD.left + 90, y, 8, 18))
        for y in (FIELD.top, FIELD.bottom):  # 柵
            pg.draw.line(self.image, (150, 100, 55), (FIELD.left, y),
                         (FIELD.right, y), 6)
            for x in range(FIELD.left, FIELD.right + 1, 58):
                pg.draw.rect(self.image, (120, 75, 40), (x - 4, y - 10, 9, 20))

    def draw_tree(self, x: int, y: int, radius: int):
        """
        背景に，上から見た木を1本描く
        引数1 x：中心のx座標
        引数2 y：中心のy座標
        引数3 radius：葉の半径
        """
        pg.draw.circle(self.image, (50, 90, 40), (x + 8, y + 10), radius)
        pg.draw.circle(self.image, (40, 120, 55), (x, y), radius)
        pg.draw.circle(self.image, (65, 150, 65), (x - 8, y - 8),
                       radius * 2 // 3)
        pg.draw.circle(self.image, (105, 180, 80), (x - 12, y - 14),
                       radius // 3)


class Bird:
    """
    ゲームキャラクター（こうかとん）に関するクラス
    """
    delta = {  # 押下キーと移動量の辞書
        pg.K_UP: (0, -1),
        pg.K_DOWN: (0, +1),
        pg.K_LEFT: (-1, 0),
        pg.K_RIGHT: (+1, 0),
    }

    walk_speed = 1  # 歩く速さ
    dash_speed = 3  # 走る速さ

    def __init__(self):
        """
        こうかとん画像Surfaceを生成し，左のスタート位置に置く
        """
        img0 = pg.transform.rotozoom(pg.image.load("img/5.png"), 0, 1.4)
        img = pg.transform.flip(img0, True, False)  # 右向き
        self.imgs = {+1: img, -1: img0}  # 右向きと左向き
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midleft = (FIELD.left + 10, FIELD.centery)
        self.speed = self.walk_speed

    def get_mv(self, key_lst: list[bool]) -> list[int]:
        """
        押下キーから移動の向きを求める
        引数 key_lst：押下キーの真理値リスト
        戻り値：横方向と縦方向の向き
        """
        sum_mv = [0, 0]
        for k, mv in __class__.delta.items():
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        return sum_mv

    def update(self, sum_mv: list[int], screen: pg.Surface):
        """
        柵の内側でこうかとんを移動させ，画面に転送する
        引数1 sum_mv：横方向と縦方向の向き
        引数2 screen：画面Surface
        """
        if sum_mv[0] != 0:
            self.image = self.imgs[sum_mv[0]]
        self.rect.move_ip(self.speed*sum_mv[0], self.speed*sum_mv[1])
        self.rect.clamp_ip(FIELD)
        screen.blit(self.image, self.rect)


# 追加機能:ダッシュ
class Stamina:
    """
    スタミナに関するクラス
    """
    def __init__(self):
        """
        スタミナを満タンにし，ゲージRectを生成する
        """
        self.max_value = 50  # スタミナの最大値
        self.cost = 1  # ダッシュ中に1フレームで減る量
        self.recover = 0.5  # 1フレームで回復する量
        self.value = self.max_value  # 現在の残量
        self.exhausted = False  # 使い切って回復を待っているか
        self.rect = pg.Rect(0, 0, 60, 8)

    def update(self, dashing: bool, bird: Bird, screen: pg.Surface):
        """
        スタミナを増減し，ゲージを画面に転送する
        引数1 dashing：ダッシュしているならTrue
        引数2 bird：こうかとん
        引数3 screen：画面Surface
        """
        if dashing:
            self.value = max(self.value - self.cost, 0)
        else:
            self.value = min(self.value + self.recover,
                             self.max_value)
        if self.value == 0:
            self.exhausted = True
        elif self.value >= self.max_value / 2:  # 半分まで回復したら走れる
            self.exhausted = False

        # ゲージはこうかとんの頭上に出す
        self.rect.midbottom = (bird.rect.centerx, bird.rect.top - 4)
        bar = self.rect.copy()
        bar.width = int(self.rect.width * self.value / self.max_value)
        if self.exhausted:
            color = (220, 40, 40)
        else:
            color = (0, 200, 255)
        pg.draw.rect(screen, (255, 255, 255), self.rect.inflate(4, 4))  # 枠
        pg.draw.rect(screen, (80, 90, 110), self.rect)
        pg.draw.rect(screen, color, bar)


class Oni:  
    """
    ときどき振り向く鬼のこうかとんに関するクラス
    状態はstudy（下を向いている），notice（振り向きかけ），look（振り向き）
    """
    nums = {"study": 1, "notice": 0, "look": 2}  # 状態ごとの画像番号
    secs = {"study": (2.0, 6.5), "notice": (0.5, 1.2), "look": (2.0, 2.0)} #振り向くまでの時間を定義する行
    nexts = {"study": "notice", "notice": "look", "look": "study"}
    words = "こうかとんがころんだ"

    def __init__(self):
        """
        画像Surfaceを生成し，右端に置く
        """
        self.imgs = {}
        for state, num in __class__.nums.items():
            img = pg.image.load(f"img/{num}.png")
            img = pg.transform.rotozoom(img, 0, 2.6)
            self.imgs[state] = pg.transform.flip(img, True, False)
        self.shade = pg.Surface(FIELD.size)  # 見られている間に重ねる赤色
        self.shade.fill((220, 40, 40))
        self.shade.set_alpha(50)
        self.change_state("study")

    def change_state(self, state: str):
        """
        状態と画像を切り替え，続くフレーム数を決める
        引数 state：次の状態
        """
        self.state = state
        self.life = int(random.uniform(*__class__.secs[state]) * 60)
        self.tmr = 0
        self.image = self.imgs[state]
        self.rect = self.image.get_rect()
        self.rect.midright = (FIELD.right - 10, FIELD.centery)

    def update(self, screen: pg.Surface):
        """
        時間が来たら次の状態へ移り，鬼とかけ声を画面に転送する
        引数 screen：画面Surface
        """
        self.tmr += 1
        if self.tmr >= self.life:
            self.change_state(__class__.nexts[self.state])

        color = (30, 40, 90)
        if self.state == "study":  # 1文字ずつ増やす
            num = (len(__class__.words) - 2) * self.tmr // self.life + 1
            text = __class__.words[:num]
        elif self.state == "notice":
            text = __class__.words[:-1]
        else:
            text = __class__.words + "！"
            color = (220, 40, 40)
            screen.blit(self.shade, FIELD)
        screen.blit(self.image, self.rect)
        draw_text(screen, text, 44, color, (WIDTH // 2, 38))


class Result:
    """
    勝敗の表示に関するクラス
    """
    def __init__(self, clear: bool):
        """
        勝敗に合わせて画像と文字を決める
        引数 clear：クリアしたならTrue
        """
        if clear:
            num, self.text = 6, "タッチ成功！"
        else:
            num, self.text = 8, "みつかった！"
        self.image = pg.transform.rotozoom(
            pg.image.load(f"img/{num}.png"), 0, 3.6)
        self.rect = pg.Rect(0, 0, 460, 400)
        self.rect.center = (WIDTH // 2, 390)

    def update(self, screen: pg.Surface):
        """
        勝敗の枠，文字，画像を画面に転送する
        引数 screen：画面Surface
        """
        pg.draw.rect(screen, (255, 250, 230), self.rect, border_radius=24)
        pg.draw.rect(screen, (30, 40, 90), self.rect, 6, border_radius=24)
        draw_text(screen, self.text, 56, (220, 40, 40),
                  (self.rect.centerx, self.rect.top + 70))
        center = (self.rect.centerx, self.rect.top + 250)
        screen.blit(self.image, self.image.get_rect(center=center))


def main():
    pg.display.set_caption("こうかとんがころんだ")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    field = Field()
    bird = Bird()
    oni = Oni()
    stamina = Stamina()  # 追加機能:ダッシュ
    clock = pg.time.Clock()

    while True:
        key_lst = pg.key.get_pressed()
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.KEYDOWN and  event.key == pg.K_LSHIFT:
                bird.speed == 10
        screen.blit(field.image, (0, 0))
        oni.update(screen)

        sum_mv = bird.get_mv(key_lst)
        caught = oni.state == "look" and sum_mv != [0, 0]
        if caught:  # 見つかったら，その場から動かさない
            sum_mv = [0, 0]

        # 追加機能:ダッシュ ここから
        # 左シフトを押して移動していて，回復待ちでなければダッシュする
        dashing = (key_lst[pg.K_LSHIFT] and sum_mv != [0, 0]
                   and not stamina.exhausted)
        if dashing:
            bird.speed = Bird.dash_speed
        else:
            bird.speed = Bird.walk_speed
        # 追加機能:ダッシュ ここまで

        bird.update(sum_mv, screen)
        stamina.update(dashing, bird, screen)  # 追加機能:ダッシュ

        # 鬼に見つかるか，触れたら終了
        if caught or bird.rect.colliderect(oni.rect.inflate(-40, -40)):
            Result(not caught).update(screen)
            pg.display.update()
            time.sleep(3)
            return

        pg.display.update()
        clock.tick(60)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()

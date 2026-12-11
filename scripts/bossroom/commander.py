"""A small panel for ordering the host's hero around while the owner plays the client window.

Buttons, or a text line that takes Russian words (typed, or dictated with Windows Win+H).
An order stays in force until the next one. Run after two_players.py:  python commander.py
"""
import queue
import threading
import time

from alttester import AltDriver, By
from alttester.exceptions import NotFoundException

from bot import chars, hp, move, flat, SC, SENDER, ASM
from break_helpers import breakables, broken
from popups import close_popups
from stone import action_id
from switch import NEAR, FAR

ORDERS = (  # order, button text, word stems
    ("come", "Ко мне бегом", ("бегом", "в комнату", "беги")),
    ("follow", "За мной", ("за мной", "следуй", "иди сюда", "ко мне")),
    ("stay", "Стой", ("стой", "жди", "стоп", "замри")),
    ("button", "На кнопку", ("кнопк",)),
    ("crystals", "Кристаллы", ("кристал",)),
    ("fight", "Бей врагов", ("бей", "атак", "дерись", "враг", "моб")),
)


def parse(text):
    """The order named in the text, or None. A negation is not guessed at."""
    low = " ".join(text.lower().replace("ё", "е").split())
    if not low or low.startswith("не "):
        return None
    for order, _, stems in ORDERS:
        if any(s in low for s in stems):
            return order
    return None


class Hero:
    def __init__(self, host):
        self.host = host
        self.order, self.post = "follow", None
        me = chars(host)["PlayerAvatar0"]
        self.skill = me.get_component_property(SC, "CharacterClass.Skill1.ActionID.ID", ASM)
        kind = str(me.get_component_property(SC, "CharacterClass.CharacterType", ASM))
        self.reach = 7.0 if kind in ("Archer", "Mage", "1", "2") else 1.8

    def set(self, order):
        self.order, self.post = order, None

    def act(self, skill, target):
        self.host.find_object(By.NAME, "PlayerAvatar0").call_component_method(
            SENDER, "RequestAction", ASM, parameters=[{"ID": skill}, 4, target.get_component_property(
                "Unity.Netcode.NetworkObject", "NetworkObjectId", "Unity.Netcode.Runtime")])

    def hit(self, me, target):
        if flat(me, target) > self.reach:
            move(self.host, me, target.worldX, 0.0, target.worldZ)
        else:
            self.act(self.skill, target)

    def step(self):
        """One decision; returns a line for the panel."""
        everyone = chars(self.host)
        me = everyone.pop("PlayerAvatar0")
        owner = everyone.pop("PlayerAvatar1", None)
        if hp(me) <= 0:
            return "герой упал"
        if owner is not None and hp(owner) <= 0:
            if flat(me, owner) > 1.8:
                move(self.host, me, owner.worldX, 0.0, owner.worldZ)
            else:
                self.act(action_id(self.host, "ReviveActionPrototype"), owner)
            return "поднимаю вас"
        foes = sorted((o for k, o in everyone.items() if not str(k).startswith("PlayerAvatar")), key=lambda o: flat(me, o))
        if self.order == "come" and owner is not None:  # run to the owner, ignoring enemies
            if flat(me, owner) > 3:
                move(self.host, me, owner.worldX, 0.0, owner.worldZ - 2)
                return "бегу к вам"
            self.set("follow")
        if self.order == "stay":
            return "стою"
        if self.order == "button":
            if self.post is None:  # the switch the owner is not on, otherwise the one nearer to the hero
                spots = [NEAR, FAR]
                if owner is not None:
                    free = [p for p in spots if abs(owner.worldX - p[0]) + abs(owner.worldZ - p[2]) > 2]
                    spots = free or spots
                self.post = min(spots, key=lambda p: abs(me.worldX - p[0]) + abs(me.worldZ - p[2]))
            if abs(me.worldX - self.post[0]) + abs(me.worldZ - self.post[2]) > 0.7:
                move(self.host, me, *self.post)
                return "иду на кнопку"
            return "держу кнопку (до новой команды)"
        if self.order == "crystals":
            left = [o for i, o in breakables(self.host).items()
                    if "crystal" in o.name.lower() and broken(self.host, i) is False]
            if not left:
                return "целых кристаллов рядом не вижу"
            self.hit(me, min(left, key=lambda o: flat(me, o)))
            return "бью кристалл, осталось %d" % len(left)
        radius = 25 if self.order == "fight" else 7
        foe = next((o for o in foes[:4] if flat(me, o) < radius and hp(o) > 0), None)
        if foe is not None:
            self.hit(me, foe)
            return "дерусь"
        if self.order == "follow" and owner is not None and flat(me, owner) > 3:
            move(self.host, me, owner.worldX - 1.5, 0.0, owner.worldZ)
            return "иду за вами"
        return "жду"


def worker(orders, status, stop):
    try:
        host = AltDriver(port=13000, app_name="BossHost", timeout=60)
        client = AltDriver(port=13000, app_name="BossClient", timeout=60)
        for d in (host, client):
            close_popups(d)
        client.stop()  # the owner's window is left alone from here
        hero = Hero(host)
    except Exception as e:
        status.put("нет связи с игрой: %s" % type(e).__name__)
        return
    while not stop.is_set():
        while not orders.empty():
            hero.set(orders.get())
        try:
            status.put(hero.step())
        except (NotFoundException, KeyError):
            pass  # something despawned between two requests
        except Exception as e:
            status.put("связь прервалась: %s" % type(e).__name__)
            break
        time.sleep(0.3)
    host.stop()


def main():
    import tkinter as tk

    orders, status, stop = queue.Queue(), queue.Queue(), threading.Event()
    root = tk.Tk()
    root.title("Команды напарнику")
    root.attributes("-topmost", True)
    shown = tk.Label(root, text="подключаюсь...", font=("Segoe UI", 12), width=38)
    shown.pack(pady=6)
    bar = tk.Frame(root)
    bar.pack(padx=8)
    for order, text, _ in ORDERS:
        tk.Button(bar, text=text, font=("Segoe UI", 12), command=lambda o=order: orders.put(o)).pack(side="left", padx=3)
    entry = tk.Entry(root, font=("Segoe UI", 12), width=40)
    entry.pack(pady=8)
    hint = tk.Label(root, text="Напишите команду и Enter (голосом: Win+H)")
    hint.pack(pady=(0, 6))

    def send(_):
        order = parse(entry.get())
        hint.config(text="понял: " + dict((o, t) for o, t, _ in ORDERS)[order] if order else "не понял: " + entry.get())
        if order:
            orders.put(order)
        entry.delete(0, "end")

    def refresh():
        while not status.empty():
            shown.config(text=status.get())
        root.after(200, refresh)

    entry.bind("<Return>", send)
    threading.Thread(target=worker, args=(orders, status, stop), daemon=True).start()
    refresh()
    root.mainloop()
    stop.set()


if __name__ == "__main__":
    main()

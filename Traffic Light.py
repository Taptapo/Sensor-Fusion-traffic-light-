import machine
import utime

# ── Светофор 1 — Главная дорога (левый) ──────────────────────────────────────
green1  = machine.Pin(2,  machine.Pin.OUT)
yellow1 = machine.Pin(3,  machine.Pin.OUT)
red1    = machine.Pin(4,  machine.Pin.OUT)

# ── Светофор 2 — Второстепенная дорога A ──────────────────────────────────────
green2  = machine.Pin(6,  machine.Pin.OUT)
yellow2 = machine.Pin(7,  machine.Pin.OUT)
red2    = machine.Pin(8,  machine.Pin.OUT)

# ── Светофор 3 — Главная дорога (правый) ─────────────────────────────────────
green3  = machine.Pin(10, machine.Pin.OUT)
yellow3 = machine.Pin(11, machine.Pin.OUT)
red3    = machine.Pin(12, machine.Pin.OUT)

# ── Светофор 4 — Второстепенная дорога B ─────────────────────────────────────
green4  = machine.Pin(18, machine.Pin.OUT)
yellow4 = machine.Pin(19, machine.Pin.OUT)
red4    = machine.Pin(20, machine.Pin.OUT)

# ── Датчик A (второстепенная дорога A, пины 16/15) ───────────────────────────
trigA = machine.Pin(16, machine.Pin.OUT)
echoA = machine.Pin(15, machine.Pin.IN)

# ── Датчик B (второстепенная дорога B, пины 17/14) ───────────────────────────
trigB = machine.Pin(17, machine.Pin.OUT)
echoB = machine.Pin(14, machine.Pin.IN)

# ── Настройки времени ─────────────────────────────────────────────────────────
YELLOW_DURATION   = 1.5   # жёлтый (сек)
PAUSE_ON_DETECT   = 2.0   # пауза после обнаружения (сек)
PAUSE_AFTER_CLEAR = 2.0   # пауза после исчезновения (сек)
POLL_INTERVAL     = 0.2   # интервал опроса датчиков (сек)

# ── Вспомогательные функции ───────────────────────────────────────────────────

def set_all(s1_r=0, s1_y=0, s1_g=0,
            s2_r=0, s2_y=0, s2_g=0,
            s3_r=0, s3_y=0, s3_g=0,
            s4_r=0, s4_y=0, s4_g=0):
    """Установить состояние всех 12 ламп одним вызовом."""
    red1.value(s1_r);    yellow1.value(s1_y); green1.value(s1_g)
    red2.value(s2_r);    yellow2.value(s2_y); green2.value(s2_g)
    red3.value(s3_r);    yellow3.value(s3_y); green3.value(s3_g)
    red4.value(s4_r);    yellow4.value(s4_y); green4.value(s4_g)


def get_distance(trig, echo, timeout_us=30000):
    """
    Измерить расстояние ультразвуком (HC-SR04).
    Возвращает расстояние в сантиметрах или -1 при таймауте.
    """
    trig.low()
    utime.sleep_us(5)
    trig.high()
    utime.sleep_us(10)
    trig.low()

    start_wait = utime.ticks_us()

    pulse_start = utime.ticks_us()
    while echo.value() == 0:
        pulse_start = utime.ticks_us()
        if utime.ticks_diff(pulse_start, start_wait) > timeout_us:
            return -1

    pulse_end = utime.ticks_us()
    while echo.value() == 1:
        pulse_end = utime.ticks_us()
        if utime.ticks_diff(pulse_end, start_wait) > timeout_us:
            return -1

    duration = utime.ticks_diff(pulse_end, pulse_start)
    return (duration * 0.0343) / 2


def car_detected(trig, echo, label=""):
    """True если датчик видит объект в зоне 2–30 см (машина подъехала)."""
    dist = get_distance(trig, echo)
    if 2 < dist < 30:
        if label:
            print("  Датчик {}: {:.1f} см — машина обнаружена".format(label, dist))
        return True
    return False


def road_clear(trig, echo):
    """True если датчик НЕ видит объект (дорога свободна)."""
    dist = get_distance(trig, echo)
    return dist > 30 or dist == -1


def all_yellow():
    """Включить жёлтый на всех светофорах и подождать."""
    print("  >>> Все ЖЁЛТЫЕ ({} сек)".format(YELLOW_DURATION))
    set_all(s1_y=1, s2_y=1, s3_y=1, s4_y=1)
    utime.sleep(YELLOW_DURATION)


def phase_main_green():
    """Нормальный режим: главная = ЗЕЛЁНЫЙ, второстепенные = КРАСНЫЙ."""
    set_all(s1_g=1, s2_r=1, s3_g=1, s4_r=1)


def phase_secondary_A_green():
    """
    Режим А: второстепенная A = ЗЕЛЁНЫЙ,
             главная и второстепенная B = КРАСНЫЙ.
    """
    set_all(s1_r=1, s2_g=1, s3_r=1, s4_r=1)


def phase_secondary_B_green():
    """
    Режим B: второстепенная B = ЗЕЛЁНЫЙ,
             главная и второстепенная A = КРАСНЫЙ.
    """
    set_all(s1_r=1, s2_r=1, s3_r=1, s4_g=1)


def handle_secondary(trig, echo, label, phase_fn):
    """
    The general logic of handling entry from a secondary road:
      1. Pause at current signals
      2. All yellow
      3. Open the secondary
      4. Wait for the sensor to be released
      5. Pause at current signals
      6. All yellow
      7. Return the main page
    """
    print("[{}] Машина! Пауза {} сек...".format(label, PAUSE_ON_DETECT))
    utime.sleep(PAUSE_ON_DETECT)

    all_yellow()

    print("[{}] Второстепенная ЗЕЛЁНЫЙ | Главная КРАСНЫЙ".format(label))
    phase_fn()

    print("[{}] Жду пока дорога освободится...".format(label))
    while not road_clear(trig, echo):
        utime.sleep(0.1)

    print("[{}] Дорога свободна! Пауза {} сек...".format(label, PAUSE_AFTER_CLEAR))
    utime.sleep(PAUSE_AFTER_CLEAR)

    all_yellow()

    print("[{}] Возврат: Главная ЗЕЛЁНЫЙ | Второстепенные КРАСНЫЙ".format(label))
    phase_main_green()
    print("[{}] Нормальный режим возобновлён.\n".format(label))


# ── Запуск ────────────────────────────────────────────────────────────────────
print("=" * 50)
print("Система умного перекрёстка запущена.")
print("  Главная дорога  : св1 ЗЕЛЁНЫЙ | св3 ЗЕЛЁНЫЙ")
print("  Второстепенная A: св2 КРАСНЫЙ")
print("  Второстепенная B: св4 КРАСНЫЙ")
print("=" * 50)
phase_main_green()

# ── Главный цикл ─────────────────────────────────────────────────────────────
while True:
    # Проверяем оба датчика; приоритет у дороги A (можно изменить)
    if car_detected(trigA, echoA, label="A"):
        handle_secondary(trigA, echoA, "Дорога A", phase_secondary_A_green)

    elif car_detected(trigB, echoB, label="B"):
        handle_secondary(trigB, echoB, "Дорога B", phase_secondary_B_green)

    utime.sleep(POLL_INTERVAL)

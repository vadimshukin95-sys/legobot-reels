# 12 балок — одна волна

Белые и серые балки EV3. Кинематическая 3D-анимация, физическая сборка не проверялась.
Вращение рукоятки передаётся через шестерни 8 и 40 зубьев. Смещение фаз шести пар задано в timeline.py.

Из корня репозитория с Python 3.13, bpy 5.2.2, NumPy, Pillow и шрифтами Inter

```sh
python scenes/ev3wave/check.py
python scenes/ev3wave/scene.py 1 496
python scenes/ev3wave/overlay.py scenes/ev3wave/frames out
python scenes/ev3wave/audio.py sound.wav
```

Команды FFmpeg см. в .github/workflows/render-ev3wave.yml.
На ветке render/ev3-wave изменение render.trigger запускает сборку.
В артефакте LEGObot-EV3-Wave-Cycles сохраняются обложка, клип без графики и готовый Reel с музыкой (1080×1920, 30 кадров/с, 19 секунд).

Геометрия из библиотеки LDraw. Авторы и лицензии указаны в заголовках файлов деталей.
LEGO® — товарный знак LEGO Group, проект с ней не связан.

# «Натрийдің сумен әрекеттесуі» бейнеролигі (40 секунд, 16:9)

## Файлдар

| Файл | Мазмұны |
|---|---|
| `natrii-su.mp4` | 1920×1080, 30 кадр/с, 40 с. Анимация, субтитрлер, фондық дыбыс |
| `natrii-su-4k.mp4` | Сол бейне, 3840×2160 (4K) |
| `natrii-su.srt` | Диктор мәтінінің субтитрлері (уақыт белгілерімен) |
| `render.py` | Бейнені қайта жасайтын скрипт: `python3 render.py [--4k]` |

Бейнеде диктордың дауысы жоқ: мәтін экранда субтитр ретінде көрсетіледі. Дауысты кейін бөлек жазып,
төмендегі уақыт кестесі бойынша қосуға болады.

## Уақыт кестесі және диктор мәтіні

| Уақыт | Көрініс | Экрандағы жазулар | Диктор |
|---|---|---|---|
| 0:00–0:06 | 1. Мөлдір ыдыстағы су, сағат әйнегіндегі натрий кесектері | «Натрий (Na)», «Су (H₂O)» | Натрий — химиялық белсенді сілтілік металл. |
| 0:06–0:14 | 2. Қорғаныш экранының ар жағында натрий суға түседі, су бетінде қалқып, жылдам қозғалады, көпіршіктер түзіледі, балқып шарға айналады | «Қорғаныш экраны», «Натрий су бетінде қалқиды», «Газ көпіршіктері», «Жылудан балқып, шарға айналады» | Сумен әрекеттескен кезде натрий гидроксиді мен сутек газы түзіледі. |
| 0:14–0:21 | 3. Макротүсірілім, баяулатылған кадр (×0,25): балқыған натрий шары, сутек көпіршіктері, жылу | «H₂↑ — сутек газы (түссіз)», «Q — жылу бөлінеді», «Сутек көпіршіктері» | Реакция барысында жылу бөлінеді. |
| 0:21–0:28 | 4. Ерітіндіге фенолфталеин тамызылады, таңқурай-қызғылт түс таралады | «Фенолфталеин», «Таңқурай-қызғылт түс», «NaOH → сілтілік орта» | Фенолфталеиннің таңқурай түске боялуы сілтілік ортаның түзілгенін дәлелдейді. |
| 0:28–0:33 | 5. Реакция теңдеуі және өнімдері | 2Na + 2H₂O → 2NaOH + H₂↑ + Q; Натрий гидроксиді, Сутек газы, Жылу энергиясы | — |
| 0:33–0:40 | 6. Сұрақтар және ескерту | 3 сұрақ, қауіпсіздік ескертуі | — |

1–4-көріністерде экранның жоғарғы бұрышында тұрақты белгі тұрады:
«Кәсіби зертханалық демонстрация · Қайталауға болмайды!»

## Ғылыми дұрыстық

- Натрийдің тығыздығы (0,97 г/см³) судан аз, сондықтан ол су бетінде қалқиды.
- Сутек бір жақтан бөлінгенде натрийді итеріп отырады, сондықтан ол су бетінде қозғалады.
- Бөлінген жылу натрийді балқытады (балқу температурасы 97,8 °C), сондықтан ол шар пішініне енеді.
- Сутек түссіз газ: көрінетіні тек көпіршіктер мен су буы. Жарылыс та, жалын да көрсетілмейді
  (кішкентай кесекпен жүргізілетін дұрыс демонстрацияда олар болмайды).
- Фенолфталеин сілтілік ортада (pH > 8,2) таңқурай-қызғылт түске боялады, бұл NaOH түзілгенін көрсетеді.

## Фотореалистік нұсқаға арналған промпттар (Veo / Sora / Runway / Kling)

Жоғарыдағы бейне — стильдендірілген анимация. Фотореалистік кадрлар керек болса, әр көріністі
төмендегі промпттармен бөлек генерациялап, жазулар мен субтитрді монтаж кезінде қосу керек.
Генераторлар кадр ішіндегі қазақша мәтінді жиі қате жазады, сондықтан жазуларды монтажда қосыңыз.

Барлық промптқа ортақ стиль:
`Photorealistic, 4K, 16:9, modern chemistry laboratory, soft purple-violet ambient background light, shallow depth of field, macro lens, slow motion, professional educational lab demonstration, no text in frame.`

1. **Scene 1 (6 s):** A clear glass beaker of water on a dark lab bench. Next to it, a small cube of silvery sodium metal with a slightly dull oxidised surface rests on a watch glass. Slow dolly-in, gentle bokeh of glassware in a purple-lit lab.
2. **Scene 2 (8 s):** Behind a transparent polycarbonate safety shield, gloved hands use metal tongs to drop a pea-sized piece of sodium into the beaker. The sodium floats on the water surface and darts around quickly, surrounded by small fizzing gas bubbles and faint wisps of steam. It melts into a small shiny silver sphere. No flame, no explosion.
3. **Scene 3 (7 s):** Extreme macro close-up in slow motion at water-surface level: a molten silver sodium bead skating on the water, colourless hydrogen bubbles forming at its underside and bursting at the surface, small ripples spreading, faint heat shimmer above. Realistic, no sparks, no fire, no exaggerated effects.
4. **Scene 4 (7 s):** A glass dropper adds three drops of colourless phenolphthalein indicator to the clear solution in the beaker; raspberry-pink colour blooms from where the drops land and spreads until the whole solution is evenly raspberry-pink. Slow motion, macro.
5. **Scene 5–6 (12 s):** Clean dark-purple background plate with soft bokeh, empty space for the equation, the list of products, the questions and the warning.

## Қауіпсіздік

Бейненің соңында ескерту көрсетіледі: «Ескерту! Бұл тәжірибені өз беттеріңше қайталауға болмайды.
Натриймен тек мұғалім кәсіби зертханада, қорғаныш құралдарымен жұмыс істейді.»

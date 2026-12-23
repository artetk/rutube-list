Установка и профили mpv для Yuki-IPTV (Debian 13 / Wayland)

Руководство по сборке локального .deb-пакета yuki-iptv на Debian 13 (включая LordOS) и готовые пресеты mpv для стабильной работы звука через ALSA и плавного воспроизведения IPTV на старых или слабых процессорах без аппаратного ускорения видео (--hwdec=no) в среде Wayland.

1. Установка Yuki-IPTV (сборка .deb из исходников)

Поскольку в репозиториях Debian 13 отсутствует готовый пакет yuki-iptv, а для работы libmpv требуется пакет разработки libmpv-dev, проще всего собрать чистый .deb-пакет одной серией команд:
bash
# 1. Скачиваем исходники
git clone https://github.com/itachi-re/yuki-iptv.git ~/yuki-iptv

# 2. Готовим структуру .deb-пакета
mkdir -p ~/yuki-iptv-pkg/DEBIAN
cp -r ~/yuki-iptv/usr ~/yuki-iptv-pkg/

cat << 'EOF' > ~/yuki-iptv-pkg/DEBIAN/control
Package: yuki-iptv
Version: 0.0.15-1
Section: video
Priority: optional
Architecture: all
Depends: python3, libmpv-dev, mpv, python3-pyqt6, python3-requests, python3-chardet, python3-gi, python3-orjson, python3-unidecode, ffmpeg, pipewire-alsa
Maintainer: Local User <user@localhost>
Description: IPTV player with EPG support
EOF

# 3. Собираем и устанавливаем пакет в систему
chmod 755 ~/yuki-iptv-pkg/DEBIAN
chmod -R 755 ~/yuki-iptv-pkg/usr/bin
dpkg-deb --build --root-owner-group ~/yuki-iptv-pkg ~/yuki-iptv_0.0.15-1_all.deb
sudo apt update && sudo apt install -y ~/yuki-iptv_0.0.15-1_all.deb

# 4. Удаляем временные папки сборки (сам .deb-файл можно оставить)
rm -rf ~/yuki-iptv ~/yuki-iptv-pkg
Используйте код с осторожностью.
(Примечание: при установке локального .deb из домашней папки apt выведет стандартное уведомление про пользователя _apt — это не ошибка, пакет устанавливается штатно).

2. Куда вставлять параметры mpv

• Через интерфейс: Настройки → Дополнительно → Пользовательские опции mpv
• Или напрямую в конфиг (предварительно закрыв плеер): ~/.config/yuki-iptv/settings.json (ключ "mpv_options").
Зачем нужны базовые флаги --ao=alsa,pulse,pipewire и --hwdec=no:
• --ao=alsa,pulse,pipewire — гарантирует вывод звука на любых звуковых картах и обходит блокировки аудиопотоков Python-приложений в окружениях с жёсткими политиками приватности (например, LordOS).
• --hwdec=no — отключает проблемное аппаратное декодирование на старой графике (Intel GMA / HD 2000–4000 / Ivy Bridge), предотвращая аварийное завершение Wayland-композитора (SIGABRT) при переходе в полноэкранный режим.

3. Упрощённые профили (рекомендуемые)

Минимальный набор флагов без агрессивного урезания фильтрации. Подходит для процессоров уровня Core 2 Duo / Pentium / старых Core i3–i5.

480p — Максимальная плавность (до 1.5 Мбит/с)

text
--ao=alsa,pulse,pipewire --hls-bitrate=1500000 --hwdec=no
Используйте код с осторожностью.

720p — Оптимальный баланс (до 3.5 Мбит/с)

text
--ao=alsa,pulse,pipewire --hls-bitrate=3500000 --hwdec=no
Используйте код с осторожностью.

1080p — Максимальное качество (без ограничения битрейта)

text
--ao=alsa,pulse,pipewire --hls-bitrate=max --hwdec=no
Используйте код с осторожностью.

4. Расширенные профили (для ультраслабых CPU / Celeron T3000)

Пресеты с максимальной разгрузкой процессора и встроенной графики за счёт упрощения алгоритмов масштабирования (bilinear / nearest), пропуска деблокинга и отключения постобработки.

1. 480p — Максимальная плавность (до 1.5 Мбит/с)

Для нестабильного интернета или максимальной разгрузки процессора.
text
--ao=alsa,pulse,pipewire --hwdec=no --hls-bitrate=1500000 --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --scale=bilinear --cscale=bilinear --dscale=bilinear --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
Используйте код с осторожностью.

2. 720p — Оптимальный баланс (до 3.5 Мбит/с)

Компромисс между чёткостью картинки и стабильным FPS.
text
--ao=alsa,pulse,pipewire --hwdec=no --hls-bitrate=3500000 --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --vd-lavc-skiploopfilter=all --scale=bilinear --cscale=bilinear --dscale=bilinear --correct-downscaling=no --sigmoid-upscaling=no --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
Используйте код с осторожностью.

3. 1080p — Экстремальный для FullHD

Максимальное урезание качества фильтрации ради возможности смотреть 1080p на устаревшем железе.
text
--ao=alsa,pulse,pipewire --hwdec=no --hls-bitrate=max --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --vd-lavc-skiploopfilter=all --vd-lavc-skipidct=all --scale=nearest --cscale=nearest --dscale=nearest --correct-downscaling=no --sigmoid-upscaling=no --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
Используйте код с осторожностью.

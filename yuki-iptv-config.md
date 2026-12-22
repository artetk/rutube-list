# Профили mpv для Yuki-IPTV (Celeron T3000 + Wayland)

Оптимизированные пресеты для плавного воспроизведения IPTV на слабых двухъядерных процессорах без аппаратного ускорения видео (VA-API/VDPAU) в среде Wayland. Снижают нагрузку на CPU и встроенную графику за счёт упрощения алгоритмов масштабирования, отключения постобработки и принудительного ограничения битрейта HLS-потока.

**Куда вставлять:** `Настройки` → `Дополнительно` → `Пользовательские опции mpv`

---

### 1. 480p — Максимальная плавность (до 1.5 Мбит/с)
Для нестабильного интернета или максимальной разгрузки процессора.
```text
--hls-bitrate=1500000 --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --scale=bilinear --cscale=bilinear --dscale=bilinear --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
```

### 2. 720p — Оптимальный баланс (до 3 Мбит/с)
Компромисс между чёткостью картинки и стабильным FPS.
```text
--hls-bitrate=3000000 --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --vd-lavc-skiploopfilter=all --scale=bilinear --cscale=bilinear --dscale=bilinear --correct-downscaling=no --sigmoid-upscaling=no --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
```

### 3. 1080p — Экстремальный для FullHD
Максимальное урезание качества фильтрации ради возможности смотреть 1080p на устаревшем железе.
```text
--hls-bitrate=max --gpu-api=opengl --opengl-es=no --vd-lavc-threads=0 --vd-lavc-skiploopfilter=all --vd-lavc-skipidct=all --scale=nearest --cscale=nearest --dscale=nearest --correct-downscaling=no --sigmoid-upscaling=no --dither-depth=no --deband=no --audio-buffer=1.0 --autosync=30 --framedrop=vo
```

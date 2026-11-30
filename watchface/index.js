import { L } from './layout'

const IMG = 'images/'
const digits = (dir) => Array.from({ length: 10 }, (_, i) => `${IMG}${dir}/${i}.png`)
const series = (dir, count, start = 0) =>
  Array.from({ length: count }, (_, i) => `${IMG}${dir}/${i + start}.png`)

// Odstęp między klatkami sekundnika: 50 ms = 20 klatek na sekundę.
// Większa wartość oszczędza baterię, mniejsza daje gładszy ruch.
const SWEEP_INTERVAL_MS = 50

let sweepTimer = null
let stopSweep = () => {}

WatchFace({
  initView() {
    const NORMAL = hmUI.show_level.ONLY_NORMAL
    const AOD = hmUI.show_level.ONAL_AOD
    const BOTH = NORMAL | AOD

    const timeFont = digits('time')
    const dataFont = digits('data')
    const dateFont = digits('date')
    const ringFrames = series('ring', L.levels)
    const weekImages = series('week', 7, 1)

    // --- tło: pełne w trybie zwykłym, oszczędne w trybie zawsze włączonego ekranu
    hmUI.createWidget(hmUI.widget.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: `${IMG}bg.png`,
      show_level: NORMAL,
    })
    hmUI.createWidget(hmUI.widget.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: `${IMG}aod_bg.png`,
      show_level: AOD,
    })

    // --- pogoda (góra): ikona + temperatura
    hmUI.createWidget(hmUI.widget.IMG_LEVEL, {
      x: L.weather.iconX,
      y: L.weather.iconY,
      image_array: series('weather', 29),
      image_length: 29,
      type: hmUI.data_type.WEATHER_CURRENT,
      show_level: NORMAL,
    })
    hmUI.createWidget(hmUI.widget.TEXT_IMG, {
      x: L.weather.tempX,
      y: L.weather.tempY,
      w: L.weather.tempW,
      type: hmUI.data_type.WEATHER_CURRENT,
      font_array: dataFont,
      h_space: 0,
      align_h: hmUI.align.CENTER_H,
      unit_sc: `${IMG}data/degree.png`,
      unit_tc: `${IMG}data/degree.png`,
      unit_en: `${IMG}data/degree.png`,
      negative_image: `${IMG}data/minus.png`,
      invalid_image: `${IMG}data/none.png`,
      show_level: NORMAL,
    })

    // --- kalorie (lewa strona): pierścień postępu do celu + liczba kcal
    hmUI.createWidget(hmUI.widget.IMG_LEVEL, {
      x: L.kcal.ringX,
      y: L.kcal.ringY,
      image_array: ringFrames,
      image_length: L.levels,
      type: hmUI.data_type.CAL,
      show_level: NORMAL,
    })
    hmUI.createWidget(hmUI.widget.TEXT_IMG, {
      x: L.kcal.textX,
      y: L.kcal.textY,
      w: L.kcal.textW,
      type: hmUI.data_type.CAL,
      font_array: dataFont,
      h_space: 0,
      align_h: hmUI.align.CENTER_H,
      invalid_image: `${IMG}data/none.png`,
      show_level: NORMAL,
    })

    // --- bateria (prawa strona): pierścień + procent
    hmUI.createWidget(hmUI.widget.IMG_LEVEL, {
      x: L.battery.ringX,
      y: L.battery.ringY,
      image_array: ringFrames,
      image_length: L.levels,
      type: hmUI.data_type.BATTERY,
      show_level: NORMAL,
    })
    hmUI.createWidget(hmUI.widget.TEXT_IMG, {
      x: L.battery.textX,
      y: L.battery.textY,
      w: L.battery.textW,
      type: hmUI.data_type.BATTERY,
      font_array: dataFont,
      h_space: 0,
      align_h: hmUI.align.CENTER_H,
      unit_sc: `${IMG}data/percent.png`,
      unit_tc: `${IMG}data/percent.png`,
      unit_en: `${IMG}data/percent.png`,
      invalid_image: `${IMG}data/none.png`,
      show_level: NORMAL,
    })

    // --- czas cyfrowy (dół); dwukropek jest częścią tła
    hmUI.createWidget(hmUI.widget.IMG_TIME, {
      hour_zero: 1,
      hour_startX: L.time.hourX,
      hour_startY: L.time.y,
      hour_array: timeFont,
      hour_space: 0,
      hour_align: hmUI.align.LEFT,
      minute_zero: 1,
      minute_startX: L.time.minuteX,
      minute_startY: L.time.y,
      minute_array: timeFont,
      minute_space: 0,
      minute_follow: 0,
      minute_align: hmUI.align.LEFT,
      show_level: BOTH,
    })

    // --- data: dzień tygodnia + DD.MM (kropka jest częścią tła)
    hmUI.createWidget(hmUI.widget.IMG_WEEK, {
      x: L.date.weekX,
      y: L.date.weekY,
      week_en: weekImages,
      week_tc: weekImages,
      week_sc: weekImages,
      show_level: BOTH,
    })
    hmUI.createWidget(hmUI.widget.IMG_DATE, {
      day_startX: L.date.dayX,
      day_startY: L.date.y,
      day_zero: 1,
      day_space: 0,
      day_align: hmUI.align.LEFT,
      day_is_character: false,
      day_en_array: dateFont,
      day_sc_array: dateFont,
      day_tc_array: dateFont,
      month_startX: L.date.monthX,
      month_startY: L.date.y,
      month_zero: 1,
      month_space: 0,
      month_align: hmUI.align.LEFT,
      month_is_character: false,
      month_en_array: dateFont,
      month_sc_array: dateFont,
      month_tc_array: dateFont,
      show_level: BOTH,
    })

    // --- wskazówki: godzinowa i minutowa także w AOD, sekundnik tylko w trybie zwykłym
    hmUI.createWidget(hmUI.widget.TIME_POINTER, {
      hour_centerX: L.center,
      hour_centerY: L.center,
      hour_posX: L.hands.hour.posX,
      hour_posY: L.hands.hour.posY,
      hour_path: `${IMG}hands/hour.png`,
      minute_centerX: L.center,
      minute_centerY: L.center,
      minute_posX: L.hands.minute.posX,
      minute_posY: L.hands.minute.posY,
      minute_path: `${IMG}hands/minute.png`,
      minute_cover_path: `${IMG}hands/cap.png`,
      minute_cover_x: L.hands.cover.x,
      minute_cover_y: L.hands.cover.y,
      show_level: BOTH,
    })
    // --- sekundnik: płynny ruch jak w zegarku automatycznym.
    // Zamiast skoku co sekundę obraz jest obracany wiele razy na sekundę
    // według czasu z dokładnością do milisekund.
    const time = hmSensor.createSensor(hmSensor.id.TIME)
    const sweepAngle = () => (time.utc % 60000) * 0.006

    const secondHand = hmUI.createWidget(hmUI.widget.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      pos_x: L.hands.second.x,
      pos_y: L.hands.second.y,
      center_x: L.center,
      center_y: L.center,
      src: `${IMG}hands/second.png`,
      angle: sweepAngle(),
      show_level: NORMAL,
    })

    const isAod = () => hmSetting.getScreenType() === hmSetting.screen_type.AOD
    let ticks = 0

    stopSweep = () => {
      if (sweepTimer !== null) {
        timer.stopTimer(sweepTimer)
        sweepTimer = null
      }
    }

    const startSweep = () => {
      stopSweep()
      if (isAod()) return
      secondHand.setProperty(hmUI.prop.ANGLE, sweepAngle())
      sweepTimer = timer.createTimer(
        SWEEP_INTERVAL_MS,
        SWEEP_INTERVAL_MS,
        () => {
          secondHand.setProperty(hmUI.prop.ANGLE, sweepAngle())
          // raz na sekundę upewnij się, że ekran nie przeszedł w tryb AOD
          ticks += 1
          if (ticks * SWEEP_INTERVAL_MS >= 1000) {
            ticks = 0
            if (isAod()) stopSweep()
          }
        },
        {}
      )
    }

    // timer działa tylko wtedy, gdy tarcza jest widoczna
    hmUI.createWidget(hmUI.widget.WIDGET_DELEGATE, {
      resume_call: startSweep,
      pause_call: () => stopSweep(),
    })
    startSweep()
  },

  onInit() {},

  build() {
    this.initView()
  },

  onDestroy() {
    stopSweep()
  },
})

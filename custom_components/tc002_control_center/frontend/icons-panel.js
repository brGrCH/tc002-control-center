import { onLanguageChange, tr } from "./i18n.js";
import { iconButton, uiIcon } from "./ui.js";
import { homeColorArt } from "./home-icon-art.js";

let art;
onLanguageChange(() => {
  art = {
  sun: [tr("Sonne"), "wetter sun hell", 0xFFD044, ".1.11.1. .......1 1.1111.. 00111101 10111100 ..1111.1 1....... .1.11.1."],
  cloud: [tr("Wolke"), "wetter cloud bewölkt", 0xB9D8FA, "........ ...11... ..1111.. .111111. 11111111 11111111 .111111. ........"],
  rain: [tr("Regen"), "wetter rain wasser", 0x5CB7FF, "...11... ..1111.. .111111. 11111111 .111111. ..1.1... .1.1.1.. ....1..."],
  heart: [tr("Herz"), "heart liebe", 0xFF5472, "........ .11..11. 11111111 11111111 .111111. ..1111.. ...11... ........"],
  battery: [tr("Akku"), "battery strom energie", 0x77E692, "........ 111111.. 100001.. 1111011. 1111011. 100001.. 111111.. ........"],
  house: [tr("Haus"), "home zuhause", 0xFFB476, "...11... ..1111.. .111111. 11111111 .110011. .110011. .110011. ........"],
  drop: [tr("Tropfen"), "wasser feuchte humidity drop", 0x50C7FC, "...11... ...11... ..1111.. ..1111.. .111111. .111111. ..1111.. ........"],
  bolt: [tr("Blitz"), "strom energie power lightning", 0xFFE06A, "....11.. ...11... ..11.... .111111. ....11.. ...11... ..11.... ..1....."],
  air: [tr("Luft"), "co2 air wind lüften", 0x65DFC5, "........ ....11.. 11111.1. ......1. 111111.. .....11. 11111.1. .....1.."],
  heat: [tr("Temperatur"), "temperature thermometer warm", 0xFF7664, "...11... ..1..1.. ..1.11.. ..1.11.. ..1.11.. .11.111. .111111. ..1111.."],
  check: [tr("Haken"), "ok check fertig", 0x85E3B4, "........ .......1 ......11 .....11. 11..11.. .1111... ..11.... ........"],
  bell: [tr("Glocke"), "bell alarm meldung", 0xD6ACFD, "...11... ..1111.. ..1111.. ..1111.. .111111. 11111111 ........ ...11..."],
  moon: [tr("Mond"), "night moon nacht ruhe", 0xE8DC9D, "...11... ..11.... .11..... .11..... .11....1 .111..11 ..11111. ...111.."],
  snow: [tr("Schnee"), "kalt winter snow frost", 0xA9E5FF, "...1.... .1.1.1.. ..111... 1111111. ..111... .1.1.1.. ...1.... ........"],
  umbrella: [tr("Regenschirm"), "regen umbrella wetter", 0xC8A8FF, "...1.... .111110. 1111111. ...1.... ...1.... ...1.... .1.1.... ..1....."],
  fire: [tr("Flamme"), "fire warm hitze heizung", 0xFF8551, "....1... ...11... ..111... .11111.. .111111. .110111. .110011. ..1111.."],
  fan: [tr("Ventilator"), "fan lüftung luft klima", 0x83DFDC, "...111.. ...111.. ....1... .111111. .111.11. ...1.... ..111... ..111..."],
  bulb: [tr("Lampe"), "light licht beleuchtung bulb", 0xFFE46A, "..1111.. .111111. .111111. ..1111.. ...11... ...11... ..1111.. ...11..."],
  outlet: [tr("Steckdose"), "strom outlet plug", 0x91D3F5, ".111111. 11....11 1......1 1.1..1.1 1.1..1.1 1......1 11....11 .111111."],
  door: [tr("Tür"), "door eingang offen geschlossen", 0xF5BC84, ".11111.. .11..11. .11...1. .11.1.1. .11...1. .11...1. .111111. .1....1."],
  window: [tr("Fenster"), "window offen lüften", 0x9ADAFF, "11111111 1..11..1 1..11..1 11111111 11111111 1..11..1 1..11..1 11111111"],
  lock: [tr("Schloss"), "lock security alarm verriegelt", 0xEFD26B, "..1111.. .11..11. .1....1. 11111111 11111111 111..111 111..111 11111111"],
  key: [tr("Schlüssel"), "key zugang schloss", 0xEAC17D, "..1111.. .11..11. .1....1. .11..11. ..1111.. ...11... ...111.. ...11..."],
  wifi: [tr("WLAN"), "wifi netzwerk signal internet", 0x6FD9EA, "..1111.. .1....1. 1......1 ..1111.. .1....1. ...11... ........ ...11..."],
  offline: [tr("Getrennt"), "offline getrennt signal störung", 0xF78D85, "1.1111.. .1....1. 1.1....1 ...111.. .1..1.1. ...111.. ......1. ...11..1"],
  mail: [tr("Brief"), "mail message nachricht", 0xB7C8FF, "........ 11111111 11....11 1.1..1.1 1..11..1 1......1 11111111 ........"],
  info: ["Information", "info hinweis meldung", 0x79D5FF, "..1111.. .11..11. 11.11.11 11....11 11.11.11 11.11.11 .11..11. ..1111.."],
  warning: [tr("Achtung"), "warning alarm warnung fehler", 0xFFC657, "...11... ..1111.. ..1..1.. .11..11. .11..11. 11111111 111..111 11111111"],
  music: [tr("Musik"), "music audio ton note", 0xC4ACFF, "...1111. ...1..1. ...1111. ...1..1. ...1..1. .111.11. .111.11. ........"],
  speaker: [tr("Lautsprecher"), "speaker audio volume lautstärke", 0x9CC5FF, "...11... ..111.1. 11111..1 11111.11 11111.11 11111..1 ..111.1. ...11..."],
  mute: [tr("Stumm"), "mute lautlos audio volume", 0xC2A4C9, "...11... ..111... 11111.1. 11111..1 11111.1. 11111... ..111... ...11..."],
  timer: [tr("Timer"), "time dauer uhr countdown", 0x9DDE91, "...11... ..1111.. .1....1. 1..1...1 1..11..1 1......1 .1....1. ..1111.."],
  calendar: [tr("Kalender"), "calendar datum termine zeitplan", 0xA1D8FF, ".1....1. 11111111 11111111 1......1 1.11.1.1 1.11...1 1......1 11111111"],
  chart: [tr("Verlauf"), "chart trend diagramm graph", 0x81D6B8, "1....... 1.....1. 1....1.1 1...1... 1.11.... 11...... 1....... 11111111"],
  car: [tr("Auto"), "car fahrzeug garage", 0x99D4F6, "........ ..1111.. .11..11. 11111111 11....11 11111111 .1....1. ........"],
  plant: [tr("Pflanze"), "plant garten feuchtigkeit", 0x91DE83, "...1.11. .1.111.. .1111... ...1.... .111111. .111111. ..1111.. ..1111.."],
  coffee: [tr("Kaffee"), "coffee tasse kueche küche", 0xECB187, "...1.1.. ..1.1... 1111111. 1....111 1....1.1 .111111. ..1111.. .111111."],
  person: ["Person", "person präsent präsenz motion bewegung", 0x88D4F4, "...11... ...11... ..1111.. .111111. .1.11.1. ...11... ..1..1.. .11..11."],
  up: [tr("Pfeil hoch"), "up steigend pfeil", 0x8EDC9E, "...11... ..1111.. .111111. 11111111 ...11... ...11... ...11... ...11..."],
  down: [tr("Pfeil runter"), "down fallend pfeil", 0xEF9C8B, "...11... ...11... ...11... ...11... 11111111 .111111. ..1111.. ...11..."],
};
});

export let iconCategories;
onLanguageChange(() => {
  iconCategories = [
  ["all", tr("Alle"), "apps", "▦"], ["colorful", tr("Mehrfarbig"), "palette-outline", "◐"],
  ["weather", tr("Wetter"), "weather-partly-cloudy", "☼"],
  ["climate", tr("Raumklima"), "thermometer", "♨"], ["home", tr("Zuhause"), "home-outline", "⌂"],
  ["rooms", tr("Räume"), "floor-plan", "▤"], ["furniture", tr("Möbel"), "sofa-outline", "▰"],
  ["smart-home", "Smart Home", "home-automation", "⌂"], ["household", tr("Haushalt"), "washing-machine", "▣"],
  ["power", tr("Energie"), "lightning-bolt-outline", "ϟ"], ["status", "Status", "check-circle-outline", "✓"],
  ["time", tr("Zeit & Medien"), "clock-outline", "◷"], ["own", tr("Eigene"), "folder-outline", "▱"],
  ["animated", tr("Animiert"), "play-circle-outline", "▶"],
];
});
const originalGroups = {
  weather: "sun cloud rain moon snow umbrella", climate: "drop air heat fire fan plant",
  home: "house bulb outlet door window lock key car coffee person", power: "battery bolt",
  status: "heart check wifi offline mail info warning chart up down", time: "bell music speaker mute timer calendar",
};
let addedArt;
onLanguageChange(() => {
  addedArt = {
  weather: {
    partly: [tr("Sonne und Wolken"), 0xFFCD59, "48 3C 7E 3C 7C FE FF 7E", "teilweise bewölkt partly cloudy"],
    drizzle: [tr("Nieselregen"), 0x79C6FA, "18 3C 7E FF 7E 00 24 48", "regen leicht rain"],
    downpour: [tr("Starkregen"), 0x70A9FF, "18 3C 7E FF 7E 54 A8 54", "regen schwer rain shower"],
    thunder: [tr("Gewitter"), 0xFCE264, "18 3C 7E FF 7E 18 30 20", "sturm blitz thunder storm"],
    sleet: [tr("Schneeregen"), 0xA9E5FF, "18 3C 7E FF 7E 24 76 24", "winter hagel schnee"],
    fog: [tr("Nebel"), 0xB9C8DC, "00 18 3C 7E 00 FF 00 FF", "grau dunst fog"],
    rainbow: [tr("Regenbogen"), 0xF8A9D4, "3C 66 C3 99 A5 A5 A5 00", "rainbow wetter farben"],
    windy: ["Wind", 0xA6E7FF, "06 09 7E 00 7C 02 12 0C", "wind böe sturm"],
    sunrise: [tr("Sonnenaufgang"), 0xF7AB54, "10 38 10 00 18 3C FF 00", "morgen sunrise"],
    sunset: [tr("Sonnenuntergang"), 0xFF986F, "10 10 38 10 18 3C FF 00", "abend sunset"],
  },
  climate: {
    co2: ["CO₂", 0x83D9B1, "00 69 92 92 69 06 02 06", "co2 kohlendioxid raumluft luft"],
    dry: [tr("Trockene Luft"), 0xF7B364, "10 18 3C 34 62 66 3C 00", "feuchte trocken dry"],
    wet: [tr("Hohe Luftfeuchte"), 0x54C6FD, "20 70 74 2E 0E 24 70 20", "wasser feucht humidity"],
    ice: ["Frost", 0x91DAFF, "18 24 42 5A 5A 42 24 18", "kalt eis ice"],
    radiator: [tr("Heizkörper"), 0xF08563, "00 7E 55 55 55 55 7E 24", "heizung radiator wärme"],
    ac: [tr("Klimaanlage"), 0x8CE0FF, "FF 81 BD FF 00 49 49 00", "kühlung klima air conditioning"],
    water: [tr("Wasserstand"), 0x64BCFF, "81 81 A5 DB A5 DB BD FF", "wasser tank füllstand"],
    leaf: [tr("Blatt"), 0x82DD91, "0E 12 24 4A 94 A8 50 20", "natur pflanze leaf"],
    valve: [tr("Ventil"), 0xC3D0DC, "3C 18 18 E7 BD BD E7 00", "heizung wasser valve"],
    sensor: [tr("Messsensor"), 0x82C5F4, "3C 42 99 A5 A5 99 42 3C", "entität sensor messwert"],
  },
  home: {
    garage: ["Garage", 0xADD0EF, "18 3C 7E FF 81 BD A5 BD", "auto tor garage"],
    door_open: [tr("Tür offen"), 0xFFA77C, "70 5C 44 54 44 44 7C 04", "tür offen open door"],
    unlocked: [tr("Schloss offen"), 0xF3CC77, "3C 62 40 7E 7E 66 66 7E", "offen entsperrt lock"],
    blind: [tr("Rollladen"), 0xC6D9F7, "FF 81 FF 81 FF 81 FF 00", "rolladen jalousie cover"],
    curtain: [tr("Vorhang"), 0xC6A8F5, "FF E7 E7 A5 A5 A5 C3 00", "fenster stoff curtain"],
    lamp: [tr("Stehlampe"), 0xFFE183, "18 3C 7E 18 18 18 3C 7E", "lampe licht floor lamp"],
    robot: [tr("Saugroboter"), 0x99C7F8, "3C 42 99 A5 A5 81 42 3C", "staubsauger vacuum"],
    washer: [tr("Waschmaschine"), 0xADD3F5, "7E 56 7E 5A 66 66 5A 7E", "waschen wäsche washer"],
    dryer: [tr("Trockner"), 0xF3BD8B, "7E 6A 7E 5A 66 5A 66 7E", "wäsche dryer trocknen"],
    dishes: [tr("Geschirrspüler"), 0x88D6EB, "7E 4A 7E 5A 66 4A 66 7E", "küche spülen dishwasher"],
    fridge: [tr("Kühlschrank"), 0x9ED5EC, "3C 24 2C 3C 24 2C 24 3C", "küche kühlschrank fridge"],
    bed: [tr("Bett"), 0xC1B1F3, "00 67 75 7F 81 FF 81 00", "schlafzimmer nacht bed sleep"],
    bath: [tr("Badewanne"), 0x82CEF5, "60 40 40 FF C3 66 3C 24", "bad baden bathtub"],
    shower: [tr("Dusche"), 0x90E5F7, "70 58 30 00 28 54 28 00", "bad wasser shower"],
    pet: [tr("Pfote"), 0xF2B89B, "00 24 66 24 18 3C 7E 66", "hund katze haustier paw"],
    package: [tr("Paket"), 0xF0AE75, "18 3C 7E D3 99 99 7E 3C", "lieferung paket parcel"],
    tv: [tr("Fernseher"), 0xA1CAFE, "24 18 FF 81 81 81 FF 18", "tv fernsehen screen"],
    tap: [tr("Wasserhahn"), 0x72CFF9, "3C 18 7E DB 03 00 02 07", "wasserhahn tap"],
    chair: [tr("Sessel"), 0xD7A8F2, "3C 24 24 E7 81 FF 42 00", "wohnen sessel chair"],
  },
  power: {
    battery_low: [tr("Akku niedrig"), 0xFF806F, "00 FC 84 C6 C6 84 FC 00", "battery leer niedrig energie"],
    battery_half: [tr("Akku halbvoll"), 0xFFD67C, "00 FC 84 F6 F6 84 FC 00", "battery mittel energie"],
    battery_full: [tr("Akku voll"), 0x82DB9C, "00 FC 84 FE FE 84 FC 00", "battery voll strom"],
    charge: [tr("Lädt"), 0x7BE2BC, "00 FC 9E BC 9E 94 FC 00", "strom laden charge"],
    solar: [tr("Solaranlage"), 0xFFD875, "18 3C 18 00 7E DB 7E 18", "solar pv photovoltaik"],
    plug: [tr("Stecker"), 0x85C9F7, "24 24 7E 7E 3C 18 18 18", "strom energie plug"],
    grid: [tr("Stromnetz"), 0x9DCAFA, "18 3C 7E 18 3C 5A 99 FF", "strom netz grid mast"],
    ev: [tr("Elektroauto"), 0x80E0AA, "18 3C 66 FF DB FF 42 00", "auto laden ev tesla"],
    meter: [tr("Stromzähler"), 0xB7C6E9, "7E 42 5A 66 42 5A 42 7E", "verbrauch watt strom meter"],
    gauge: [tr("Leistung"), 0x79D9EA, "3C 42 95 99 91 81 7E 00", "watt power gauge"],
    eco: [tr("Sparmodus"), 0x85E294, "1E 3A 64 C8 90 A0 40 80", "eco sparen strom"],
  },
  status: {
    cross: [tr("Fehler"), 0xFA807D, "00 C3 66 3C 3C 66 C3 00", "fehler error nein"],
    circle_ok: [tr("Bestätigt"), 0x81DFA5, "3C 42 85 8B D1 A1 42 3C", "fertig erledigt ok bestätigung"],
    connected: [tr("Verbunden"), 0x7ECFF6, "0C 12 21 46 62 84 48 30", "link connected status netzwerk"],
    cloud_off: [tr("Cloud getrennt"), 0xF9A28F, "82 56 3C 7E 7F 7E 12 01", "offline cloud netzwerk"],
    pause: ["Pause", 0xB6C7E8, "00 66 66 66 66 66 66 00", "pause stop"],
    play: [tr("Wiedergabe"), 0x84DDA7, "40 60 70 78 7C 78 60 40", "play start abspielen"],
    sync: [tr("Synchronisieren"), 0x87D5F4, "3C 42 81 1F F8 81 42 3C", "sync refresh refresh status"],
    shield: [tr("Sicherheit"), 0x9DD5F1, "7E 42 5A 5A 66 24 18 00", "sicher security alarm"],
    movement: [tr("Bewegung"), 0x7EDAC7, "0C 0C 18 3C 5A 18 34 46", "motion präsenz bewegungsmelder"],
    standby: ["Standby", 0xA4B4D5, "18 18 5A 99 81 81 42 3C", "standby power ruhe"],
  },
  time: {
    hourglass: [tr("Sanduhr"), 0xE8D38A, "7E 42 24 18 18 24 5A 7E", "timer warten hourglass"],
    alarm: [tr("Wecker"), 0xFFD275, "42 24 7E 42 5A 42 7E 42", "wecker alarm zeit"],
    date: [tr("Datum"), 0x94D4F5, "24 FF 81 BD A5 BD 81 FF", "datum tag calendar"],
    headphones: [tr("Kopfhörer"), 0xC3B1F8, "3C 42 81 81 C3 C3 C3 00", "musik audio headphones"],
    radio: ["Radio", 0xFFC28D, "02 04 08 7E 42 5A 42 7E", "radio sender audio"],
    mic: [tr("Mikrofon"), 0xCDAEF7, "18 3C 3C 3C 5A 24 18 3C", "microphone mikrofon audio assist"],
    drum: [tr("Trommel"), 0xE9B4E2, "48 30 3C 66 7E 5A 66 3C", "musik percussion ton"],
    speaker_wave: [tr("Ton aktiv"), 0x9DD8FF, "12 19 59 F9 F9 59 19 12", "lautstärke audio signal"],
    left_arrow: [tr("Pfeil links"), 0xADD8F1, "00 10 30 7F 7F 30 10 00", "zurück pfeil left"],
    right_arrow: [tr("Pfeil rechts"), 0xADD8F1, "00 08 0C FE FE 0C 08 00", "weiter pfeil right"],
  },
};
});

const bitmap = (name, tags, pixels, category) => ({ name, tags, width: 8, height: 8, pixels, category, source: "" });
let colorArt;
onLanguageChange(() => {
  colorArt = {
  sunrise: [tr("Sonnenaufgang"), "sonne morgen wetter sunrise", "weather", { y: 0xffd45c, o: 0xff883c, b: 0x6fb5ff },
    "........ ...yy... ..yyyy.. .oyyyyo. oooooooo ........ bbbbbbbb .bbbbbb."],
  weatherColors: [tr("Sonne und Regen"), "wetter wolke regenschauer rain", "weather", { y: 0xffd65a, w: 0xd7e8f6, b: 0x55b4ff },
    ".yyy.... yyyyy... .yy.ww.. ..wwwww. .wwwwwww ..b.b.b. .b.b.b.. ........"],
  hotCup: [tr("Heisse Tasse"), "kaffee tee coffee tea", "home", { w: 0xffe8b5, r: 0xe97150, b: 0x96562f },
    "..w.w... .w.w.... ........ .rrrrrr. .rbbb.rr .rrrrrr. ..rrr... .wwwww.."],
  climateColors: [tr("Temperatur"), "temperatur raumklima thermometer", "climate", { w: 0xcdeafa, r: 0xff5959, b: 0x669dce },
    "...ww... ..wrwb.. ..wrw... ..wrwb.. ..wrw... .wrrrw.. .wrrrw.. ..www..."],
  clearSky: [tr("Sonnenschein"), "sonne klar wetter uv sonnig sun", "weather", { y: 0xffeb75, o: 0xfda544, p: 0xfff5c0 },
    "o..oo..o .o....o. ..pyyy.. o.pyyo.o o.yyoo.o ..yooo.. .o....o. o..oo..o"],
  thunderColor: [tr("Gewitterwolke"), "wetter donner blitz regen thunder storm", "weather",
    { p: 0xaf9fec, d: 0x736ab5, y: 0xffdd5c, b: 0x50c5ff },
    "..ppp... .ppppp.. ppdpddp. .ddddd.. ..y.yb.. .yyy.b.. ..y.b... .y......"],
  snowColor: [tr("Schneeschauer"), "wetter schnee frost snow ice", "weather", { w: 0xe9f8ff, b: 0x78bfff, i: 0x7a82e9 },
    "..www... .wwwwb.. wwwwbbb. .bbbbbb. ........ .i..b.i. ..w..w.. .b.....i"],
  crescentNight: [tr("Mondnacht"), "wetter nacht mond sterne moon night", "weather", { y: 0xffe27e, o: 0xf7b855, b: 0x80adff },
    "..yy...b .yy..... yy...... yy.....b yy....o. .yy..oo. ..yooo.. ........"],
  rainbowSky: [tr("Regenbogen"), "wetter bunt farben rainbow", "weather", { r: 0xf6627e, y: 0xffcf58, t: 0x52ddbc, b: 0x90bbff },
    "..rrrr.. .ryyyyr. ryttttyr ry....yr r......r ........ bb....bb .b....b."],
  sunsetColor: [tr("Sonnenuntergang"), "abend sonne wetter dusk sunset", "weather",
    { p: 0xbf74fb, y: 0xffcc62, o: 0xfb8f60, d: 0x6378ef },
    "........ ........ ..yyyy.. .oyyyyo. oooooooo .pppppp. dddddddd .dddddd."],
  lampOnColor: [tr("Lampe an"), "licht lampe schalter licht an bulb", "home", { y: 0xffd664, w: 0xfff3b1, m: 0xb6cae8 },
    "y..yy..y ..wwww.. .wyyyyw. .wyyyyw. ..yyyy.. ...yy... ...mm... ...mm..."],
  lampOffColor: [tr("Lampe aus"), "licht lampe schalter bulb off", "home", { b: 0x809aba, d: 0x455d85, m: 0xa7bada },
    "........ ..bbbb.. .bddddb. .bddddb. ..bddb.. ...bb... ...mm... ...mm..."],
  windowOpenColor: [tr("Fenster offen"), "lüften fenster kontakt window open", "home", { w: 0xd6e6fa, b: 0x63bafa, g: 0x56e6b2 },
    ".wwwww.. .wbw.w.. .wbb.w.. .wbwbw.. .wbb.w.. .wbw.w.. .wwwww.g ......g."],
  smartPlugColor: [tr("Steckdose an"), "smart plug steckdose schalter socket", "home", { w: 0xe0ecf8, b: 0x668bc1, g: 0x61ecc2 },
    ".wwwww.. ww...ww. w.b.b.w. w.....w. w..b..w. ww.g.ww. .wwwww.g .......g"],
  washerColor: [tr("Waschmaschine"), "wäsche haushalt laundry washer", "home", { w: 0xdfedfb, b: 0x5ea6ef, c: 0x85f0f7, g: 0x69e9a9 },
    ".wwwww.. wbwgw.w. wwwwwww. w.bbb.w. w.bcb.w. w.bcc.w. w.bbb.w. .wwwww.."],
  vacuumColor: [tr("Saugroboter"), "roboter staubsauger reinigen robot vacuum", "home", { w: 0xe8ebff, p: 0x936be9, g: 0x65e7bf },
    "...ww... .wwppww. wppppppw wp.gg.pw wppppppw .wwppww. ..w..w.. ........"],
  co2Color: [tr("CO₂-Messwert"), "luft luftqualität co2 sensor ppm", "climate", { t: 0x58ebc8, p: 0xa481ef, w: 0xbbecff },
    "..tt.... .ttttw.. wttttww. .wwppww. wppppppw .pppppp. ..t..t.. .t..t..."],
  humidityColor: [tr("Luftfeuchte"), "wasser tropfen feuchte humidity", "climate", { b: 0x4aa4ff, c: 0x66e0f7, w: 0xcaf8fe },
    "...c.... ...cc... ..bcc... .bwccb.. .bwccbb. .bccbbb. ..bbbb.. ...bb..."],
  heatColor: [tr("Heizung an"), "warm heizen thermostat radiator heat", "climate", { r: 0xff795f, y: 0xffbb60, d: 0xc56293 },
    "..r..r.. .r..r... ..r..r.. ........ .rrrrrr. ryryryrd ryryryrd .dddddd."],
  fanColor: [tr("Lüftung"), "ventilator lüfter fan lüften ventilator", "climate", { b: 0x6cc3ff, c: 0x5ce4d3, w: 0xc2f1ff },
    "...bb... ...bbb.. .c.b.... ccwww... ..wwwcc. ....b.cc ..bbb... ...bb..."],
  solarColor: [tr("Solaranlage"), "pv photovoltaik solar energie electricity", "power", { y: 0xffce65, b: 0x8ec4fa, d: 0x556fe0 },
    "....y... ...yyy.. ....y... .bbbbbb. bddbddb. bbbbbbb. bddbddb. .bbbbbb."],
  gridColor: [tr("Stromnetz"), "strom verbrauch electricity power grid", "power", { y: 0xffe382, o: 0xffa64c, p: 0xc184f8 },
    "...yyy.. ..yyo... .yyo.... yyoo.... ..ooop.. ..oop... .oop.... op......"],
  evColor: [tr("E-Auto lädt"), "auto elektro ev wallbox fahrzeug charging", "power", { b: 0x83c4ff, w: 0xe1ecfb, g: 0x65efbb, p: 0xab93f4 },
    ".....gg. .bbb..g. bwbbw.g. bbbbb.g. bpppbgg. bb.bb... ........ ........"],
  batteryLowColor: [tr("Akku schwach"), "batterie leer laden battery low", "power", { w: 0xdde8fc, r: 0xff6e80, o: 0xffab72 },
    "........ .wwwww.. w.....w. wr....wo wr....wo w.....w. .wwwww.. ........"],
  batteryFullColor: [tr("Akku voll"), "batterie geladen battery full", "power", { w: 0xdde8fc, g: 0x55e79f, c: 0x75f4d2 },
    "........ .wwwww.. w.....w. wgggccwc wgggccwc w.....w. .wwwww.. ........"],
  wifiColor: [tr("WLAN verbunden"), "netzwerk internet online wlan wifi signal", "status",
    { p: 0xb484f2, b: 0x69afff, c: 0x63efd4 },
    "..pppp.. .p....p. p..bb..p ..b..b.. .b.cc.b. ...cc... ........ ...cc..."],
  offlineColor: [tr("WLAN getrennt"), "netzwerk internet offline ausfall wifi", "status",
    { m: 0xa6afd1, r: 0xff6a86, p: 0xc67bbc },
    "..mmmm.. .m....m. m..mm..m ..mr.m.. ..r.r... .r...r.. ........ ...pp..."],
  warningColor: [tr("Warnung"), "alarm ausrufezeichen attention warning", "status", { y: 0xffce63, o: 0xf58b57, d: 0x5d3b61, w: 0xffe9aa },
    "...yy... ..yyyy.. ..ydyy.. .oydyyw. .oydyyw. ooyyyyyo ooydyyyo .oooooo."],
  bellColor: [tr("Benachrichtigung"), "glocke alarm meldung notice bell", "time", { p: 0xbc9bfa, o: 0xfab976, y: 0xffdc8d },
    "...yy... ..yyyy.. .pyyyyo. .pyoyyo. .pooyyo. poooooop ........ ...pp..."],
  movieColor: [tr("Filmabend"), "kino media film tv netflix movie", "time", { w: 0xe5e8f8, p: 0xb680ee, c: 0x5ddbc4 },
    "w.p.w.p. .w.p.w.p wwwwwwww p......p p..cc..p p..cc..p p......p pppppppp"],
  musicColor: [tr("Musik spielt"), "musik audio radio play note", "time", { p: 0xb779f3, b: 0x65bcfb, q: 0xff81bd },
    "....pppp ....pbbp ....p..p ....p..p ..qpp..p .qqpp.qp .qq..qqp .....qq."],
  mealColor: [tr("Essen ist fertig"), "kochen küche essen food meal", "home", { w: 0xe1e9fd, r: 0xf38169, o: 0xffc370 },
    "r.r..... rrr..oo. .r..oooo .r..oro. .r..rro. .r...r.. .r...r.. .w...w.."],
  doorOpenColor: [tr("Tür offen"), "türe tür offen türkontakt door open", "home", { w: 0xd7def5, p: 0x8c73d0, c: 0x71e5c2 },
    ".wwwww.. .wpp.w.. .wpp.w.. .wpc.w.. .wpp.w.. .wpp.w.. .wpp.w.. .wppww.."],
  lockColor: [tr("Abgeschlossen"), "schloss sicher tür alarm lock security", "home", { w: 0xd6e7ff, g: 0x67e0a9, p: 0x8c86d0 },
    "..wwww.. ..w..w.. ..w..w.. .gggggg. .ggppgg. .ggppgg. .gggggg. ..gggg.."],
  chargeLoop: [tr("Akku lädt"), "battery charging blinken", "power", { w: 0xe6f4ff, g: 0x57ed8b, y: 0xffda5a },
    ["........ .wwwww.. w.....w. wg..y.ww wg.y..ww w.....w. .wwwww.. ........",
     "........ .wwwww.. w.....w. wgg.y.ww wgg.y.ww w.....w. .wwwww.. ........",
     "........ .wwwww.. w.....w. wgggy.ww wggyg.ww w.....w. .wwwww.. ........"]],
  pulseHeart: [tr("Pulsierendes Herz"), "puls herz heart liebe", "status", { r: 0xff4f7e, p: 0xffa2b6, d: 0xcb204b },
    ["........ .pp..pp. prrrrrrp rrrrrrrr .rrrrrr. ..dddd.. ...dd... ........",
     "........ ........ ..p..p.. .prrrrp. .rrrrrr. ..dddd.. ...dd... ........"]],
  rainLoop: [tr("Fallende Regentropfen"), "regen rain wetter", "weather", { w: 0xbad6ec, b: 0x519eff },
    ["...ww... ..wwww.. .wwwwww. ..b..b.. ........ .b..b... ........ ........",
     "...ww... ..wwww.. .wwwwww. ........ ..b..b.. ........ .b..b... ........",
     "...ww... ..wwww.. .wwwwww. .b..b... ........ ..b..b.. ........ .b..b..."]],
};
});
const animationDelays = { chargeLoop: 340, pulseHeart: 440, rainLoop: 220 };

export let offlineIcons;
onLanguageChange(() => {
  offlineIcons = Object.fromEntries([
  ...Object.entries(art).map(([key, [name, tags, color, rows]]) =>
    [key, bitmap(name, tags, [...rows.replaceAll(" ", "")].map((value) => value === "1" ? color : null),
      Object.keys(originalGroups).find((group) => originalGroups[group].split(" ").includes(key)))]),
  ...Object.entries(addedArt).flatMap(([group, items]) => Object.entries(items).map(([key, [name, color, rows, tags]]) => {
    const pixels = rows.split(" ").flatMap((row) =>
      Array.from({ length: 8 }, (_, x) => parseInt(row, 16) & (128 >> x) ? color : null));
    return [key, bitmap(name, tags, pixels, group)];
  })),
  ...Object.entries({ ...colorArt, ...homeColorArt }).map(([key, [name, tags, category, palette, pictures]]) => {
    const frames = (Array.isArray(pictures) ? pictures : [pictures]).map((picture) => ({
      pixels: [...picture.replaceAll(" ", "")].map((color) => palette[color] ?? null), delay_ms: animationDelays[key],
    }));
    return [key, { ...bitmap(name, tags, frames[0].pixels, category), ...(frames.length > 1 ? { frames } : {}) }];
  }),
]);
});

const iconCatalogs = {
  mdi: { name: "Material Design Icons", credit: "Pictogrammers · Apache 2.0" },
  "material-symbols": { name: "Material Symbols", credit: "Google · Apache 2.0" },
  tabler: { name: "Tabler Icons", credit: "Paweł Kuna · MIT" },
  ph: { name: "Phosphor", credit: "Phosphor Icons · MIT" },
  "fluent-emoji-flat": { name: "Fluent Emoji Flat", credit: "Microsoft · MIT", color: true },
  "fluent-emoji": { name: "Fluent Emoji", credit: "Microsoft · MIT", color: true },
  noto: { name: "Noto Emoji", credit: "Google · Apache 2.0", color: true },
};
const catalogIconId = /^([a-z0-9-]+):([a-z0-9-]{1,96})$/;

export function iconPicker() {
  return `<div class="layout-dialog-body"><div class="section-heading"><h2 id="dialog-title">${tr("Icon auswählen")}</h2>
    <button form="icon-close" value="close">${tr("Schliessen")}</button></div>
    <div class="icon-search"><label class="layout-file">${tr("Icons suchen")}<input id="icon-filter" type="search" maxlength="80"
      aria-describedby="dialog-description" placeholder="${tr("z. B. Sofa, Küche oder Bewegungsmelder")}" autofocus></label>
      <button class="with-icon" data-action="icon-search">${uiIcon("web", "◎")} ${tr("Online suchen")}</button>
      <label class="icon-upload with-icon">${uiIcon("tray-arrow-up", "↑")} ${tr("Eigene Datei")}<input type="file" id="icon-upload" accept="image/png,image/jpeg,image/gif,image/webp"></label></div>
    <button class="primary with-icon icon-create" data-action="icon-design-new">${uiIcon("pencil-plus-outline", "✎")} ${tr("Icon entwerfen")}</button>
    <p id="dialog-description" class="muted icon-search-hint">${tr("Die Suche filtert zuerst deine Bibliothek. Mit «Online suchen» sendest du den Suchbegriff an Iconify.")}</p>
    <div id="icon-selected" hidden></div><p id="icon-message" class="muted" role="status"></p>
    <section id="icon-online-section" hidden><h3>${tr("Online-Treffer")}</h3><div id="icon-online-results"></div>
      <button class="with-icon icon-more" data-action="icon-more" hidden>${uiIcon("plus", "+")} ${tr("Mehr Online-Icons")}</button></section>
    <section><div class="section-heading"><h3>${tr("Offline-Bibliothek")}</h3><small id="icon-count"></small></div>
      <div class="icon-categories subtabs" role="group" aria-label="${tr("Icon-Kategorien")}">${iconCategories.map(([key, label, icon, fallback]) =>
        `<button class="with-icon" data-action="icon-category" data-key="${key}" aria-pressed="${key === "all"}">${uiIcon(icon, fallback)}${label}</button>`).join("")}</div>
      <div id="icon-results"></div></section>
    <form method="dialog" id="icon-close"></form></div>`;
}

export function iconTiles(items, escape) {
  if (!items.length) return `<p class="empty-state">${tr("Keine Icons gefunden.")}</p>`;
  return `<div class="icon-grid">${items.map(([key, icon]) => `<article class="icon-tile">
    <button data-action="icon-choice" data-key="${escape(key)}" title="${escape(icon.name)}">
      ${icon.pixels ? `<canvas data-icon-preview="${escape(key)}" width="16" height="16" aria-hidden="true"></canvas>` : ""}
      <span>${escape(icon.name)}</span>${icon.frames ? '<small class="with-icon">' + uiIcon("play-circle-outline", "▶") + ` ${tr("Animiert")}</small>` : ""}</button>
    ${key.startsWith("icon-") ? `<div class="icon-tile-tools">
      ${!icon.source && icon.width <= 16 && icon.height <= 16 ?
        iconButton("icon-design-edit", "pencil-outline", tr("Im Icon-Designer öffnen"), "✎", 'data-key="' + escape(key) + '"') : ""}
      ${iconButton("icon-delete", "trash-can-outline", tr("{0} entfernen", escape(icon.name)), "×", 'data-key="' + escape(key) + '"')}
      </div>` : ""}
    </article>`).join("")}</div>`;
}

export function iconCandidate(bitmap, escape) {
  const catalog = iconCatalogs[bitmap.source?.split(":")[0]];
  return `<div class="icon-candidate"><div class="icon-samples">${[6, 8, 12].map((size) =>
      `<div><canvas data-icon-sample="${size}" width="16" height="16" aria-hidden="true"></canvas><small>${size} px</small></div>`).join("")}</div>
    <div><strong>${escape(bitmap.name)}</strong>
    ${bitmap.frames ? `<p class="muted">${tr("Animiert")}</p>` : ""}
    ${catalog ? `<small>${catalog.name} · ${catalog.credit}</small>` : ""}</div>
    <div class="section-buttons"><button class="primary" data-action="icon-use">${tr("Icon einsetzen")}</button>
      <button data-action="icon-store">${tr("In Bibliothek speichern und einsetzen")}</button></div></div>`;
}

function readIconPixels(image, sourceBox, width, height, smooth) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  context.imageSmoothingEnabled = smooth;
  context.imageSmoothingQuality = "high";
  context.drawImage(image, ...sourceBox, 0, 0, width, height);
  const rgba = context.getImageData(0, 0, width, height).data;
  const pixels = Array.from({ length: width * height }, (_, index) => {
    const offset = 4 * index;
    return rgba[offset + 3] < (smooth ? 96 : 128) ? null : rgba[offset] * 65536 + rgba[offset + 1] * 256 + rgba[offset + 2];
  });
  return new Set(pixels.filter((value) => value !== null)).size > 255
    ? pixels.map((value) => value === null ? null : value & 0xe0e080) : pixels;
}

export async function rasterizeIcon(imageBlob, name, source = "") {
  const url = URL.createObjectURL(imageBlob);
  const image = new Image();
  try {
    image.src = url;
    await image.decode();
    if (!image.naturalWidth || !image.naturalHeight || image.naturalWidth * image.naturalHeight > 16000000) {
      throw new Error(tr("Die Bilddatei hat eine ungültige oder zu grosse Auflösung."));
    }
    let sourceBox = [0, 0, image.naturalWidth, image.naturalHeight];
    if (source) {
      const pixels = readIconPixels(image, sourceBox, image.naturalWidth, image.naturalHeight, false);
      let minX = image.naturalWidth, minY = image.naturalHeight, maxX = -1, maxY = -1;
      pixels.forEach((pixel, index) => {
        if (pixel !== null) {
          const x = index % image.naturalWidth, y = Math.floor(index / image.naturalWidth);
          minX = Math.min(minX, x);
          minY = Math.min(minY, y);
          maxX = Math.max(maxX, x);
          maxY = Math.max(maxY, y);
        }
      });
      if (maxX === -1) throw new Error(tr("Das Icon enthält keine sichtbaren Pixel."));
      const left = Math.max(0, minX - 1), top = Math.max(0, minY - 1);
      sourceBox = [left, top, Math.min(image.naturalWidth, maxX + 2) - left, Math.min(image.naturalHeight, maxY + 2) - top];
    }
    const fit = (maxWidth, maxHeight) => {
      const [, , w, h] = sourceBox;
      const ratio = Math.min(source ? Infinity : 1, maxWidth / w, maxHeight / h);
      const width = Math.max(1, Math.floor(w * ratio + 1e-9)), height = Math.max(1, Math.floor(h * ratio + 1e-9));
      return { width, height, pixels: readIconPixels(image, sourceBox, width, height, Boolean(source)) };
    };
    const variants = source ? Object.fromEntries([6, 8, 12].map((size) => [size, fit(size, size)])
      .filter(([, variant]) => variant.pixels.some((color) => color !== null))) : null;
    const base = variants?.[12] || fit(52, 16);
    if (!base.pixels.some((value) => value !== null)) throw new Error(tr("Das Icon enthält keine sichtbaren Pixel."));
    return { name: name.slice(0, 80) || tr("Eigenes Icon"), ...base, source, ...(variants ? { variants } : {}) };
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function rasterizeGif(file, name) {
  if (!globalThis.ImageDecoder || !await ImageDecoder.isTypeSupported("image/gif")) return null;
  const data = await file.arrayBuffer();
  if (data.byteLength < 13) return null;
  const header = new DataView(data);
  const sourceWidth = header.getUint16(6, true), sourceHeight = header.getUint16(8, true);
  if (!sourceWidth || !sourceHeight || sourceWidth * sourceHeight > 1000000) return null;
  const decoder = new ImageDecoder({ data, type: "image/gif", preferAnimation: true });
  try {
    await decoder.tracks.ready;
    const count = decoder.tracks.selectedTrack?.frameCount;
    if (!count || count < 2 || count > 16) return null;
    const ratio = Math.min(1, 12 / sourceWidth, 12 / sourceHeight);
    const width = Math.max(1, Math.floor(sourceWidth * ratio + 1e-9));
    const height = Math.max(1, Math.floor(sourceHeight * ratio + 1e-9));
    const frames = [];
    for (let frameIndex = 0; frameIndex < count; frameIndex++) {
      const { image } = await decoder.decode({ frameIndex });
      try {
        frames.push({
          pixels: readIconPixels(image, [0, 0, image.displayWidth, image.displayHeight], width, height, ratio < 1),
          delay_ms: Math.max(40, Math.min(2000, Math.round((image.duration || 100000) / 10000) * 10)),
        });
      } finally {
        image.close();
      }
    }
    const poster = frames.find((frame) => frame.pixels.some((pixel) => pixel !== null));
    return poster ? { name: name.slice(0, 80) || tr("Eigenes Icon"), width, height, pixels: poster.pixels, source: "", frames } : null;
  } finally {
    decoder.close();
  }
}

// Iconify indexes English icon names. Only translate the user's explicit search.
const catalogKeywords = new Map(Object.entries({
  kueche: "kitchen", wohnzimmer: "sofa", schlafzimmer: "bed", bad: "bath", badezimmer: "bath",
  arbeitszimmer: "desk", kinderzimmer: "baby", flur: "door", balkon: "balcony", garten: "garden",
  haus: "home", wohnung: "home", moebel: "furniture", stuhl: "chair", tisch: "table",
  bett: "bed", schrank: "wardrobe", kuehlschrank: "fridge", herd: "stove", ofen: "oven",
  waschmaschine: "washing machine", saugroboter: "robot vacuum", geschirrspueler: "dishwasher",
  bewegung: "motion", bewegungsmelder: "motion sensor", bewegungssensor: "motion sensor",
  praesenzmelder: "motion sensor", tuer: "door", fenster: "window", fensterkontakt: "window sensor",
  schalter: "switch", steckdose: "power plug", lampe: "lamp", licht: "light", helligkeit: "brightness",
  heizung: "radiator", temperatur: "thermometer", luftfeuchte: "humidity", feuchtigkeit: "humidity",
  lueftung: "fan", luefter: "fan", luftqualitaet: "air quality", strom: "electricity",
  stromzaehler: "meter electric", solaranlage: "solar panel", akku: "battery", laden: "charging",
  "tuer offen": "door open", "licht an": "lightbulb on", "licht aus": "lightbulb off",
  uhr: "clock", wecker: "alarm clock", wetter: "weather", sonne: "sun", regen: "rain",
  wolke: "cloud", schnee: "snow", musik: "music", lautstaerke: "volume", warnung: "alert",
}));

function catalogQuery(term) {
  const key = term.trim().toLowerCase().replaceAll("ä", "ae").replaceAll("ö", "oe")
    .replaceAll("ü", "ue").replaceAll("ß", "ss").replace(/\s+/g, " ");
  return catalogKeywords.get(key) ?? term.trim();
}

export async function searchIconify(term) {
  const groups = [false, true].map((color) => Object.keys(iconCatalogs)
    .filter((key) => Boolean(iconCatalogs[key].color) === color));
  const responses = await Promise.allSettled(groups.map(async (catalogs, index) => {
    const limit = index === 0 ? 32 : 64;
    const url = new URL("https://api.iconify.design/search");
    url.search = new URLSearchParams({ query: catalogQuery(term), prefixes: catalogs.join(","), limit: String(limit) });
    const response = await fetch(url, { credentials: "omit", referrerPolicy: "no-referrer", signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error(tr("Online-Katalog nicht erreichbar"));
    const data = await response.json();
    return Array.isArray(data.icons) ? data.icons.filter((key) =>
      typeof key === "string" && catalogs.includes(catalogIconId.exec(key)?.[1])).slice(0, limit) : [];
  }));
  if (responses.every((response) => response.status === "rejected")) {
    throw new Error(tr("Der Online-Katalog ist gerade nicht erreichbar."));
  }
  const [mono, color] = responses.map((response) => response.value || []);
  const mixed = Array.from({ length: Math.max(mono.length, Math.ceil(color.length / 2)) }, (_, index) =>
    [color[index * 2], color[index * 2 + 1], mono[index]]).flat().filter(Boolean);
  return [...new Set(mixed)];
}

export async function fetchIconify(key) {
  const match = catalogIconId.exec(key);
  if (!match || !Object.hasOwn(iconCatalogs, match[1])) throw new Error(tr("Unbekanntes Katalog-Icon."));
  const [, catalog, name] = match;
  const url = new URL(`https://api.iconify.design/${catalog}/${name}.svg`);
  url.search = new URLSearchParams({ height: "48" });
  if (!iconCatalogs[catalog].color) url.searchParams.set("color", "#ffffff");
  const response = await fetch(url, { credentials: "omit", referrerPolicy: "no-referrer", signal: AbortSignal.timeout(8000) });
  if (!response.ok) throw new Error(tr("Das Icon konnte nicht geladen werden."));
  const blob = await response.blob();
  if (blob.size > 100000 || blob.type.split(";")[0].trim() !== "image/svg+xml") throw new Error(tr("Der Katalog hat kein gültiges Icon geliefert."));
  return rasterizeIcon(blob, name.replaceAll("-", " "), key);
}

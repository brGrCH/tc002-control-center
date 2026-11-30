import { onLanguageChange, tr } from "./i18n.js";
import { paintMotif } from "./offline-icon-shapes.js";

// Each entry points to original artwork. Keys and search terms also identify older catalog entries.
const catalog = {
  "motion": [
    ["motion-rain","Regenschauer","rain weather regen","rain"],
    ["motion-solar","Sonnenstrahlen","sun solar energy sonne","sun"],
    ["motion-signal","Funksignal","wifi signal send empfang","signal"],
    ["motion-hourglass","Sanduhr","timer time hourglass zeit","hourglass"],
    ["motion-equalizer","Klangbalken","audio music wave musik","equalizer"],
  ],
  "weather": [
    ["sun","Sonne","wetter sun hell","sun"],
    ["cloud","Wolke","wetter cloud bewölkt","cloud"],
    ["rain","Regen","wetter rain wasser","rain"],
    ["moon","Mond","night moon nacht ruhe","moon"],
    ["snow","Schnee","kalt winter snow frost","snow"],
    ["umbrella","Regenschirm","regen umbrella wetter","umbrella"],
    ["partly","Sonne und Wolken","teilweise bewölkt partly cloudy","partly"],
    ["drizzle","Nieselregen","regen leicht rain","rain",["drizzle"]],
    ["downpour","Starkregen","regen schwer rain shower","rain",["downpour"]],
    ["thunder","Gewitter","sturm blitz thunder storm","rain",["thunder"]],
    ["sleet","Schneeregen","winter hagel schnee","rain",["sleet"]],
    ["fog","Nebel","grau dunst fog","fog"],
    ["rainbow","Regenbogen","rainbow wetter farben","rainbow"],
    ["windy","Wind","wind böe sturm","wind"],
    ["sunrise","Sonnenaufgang","sonne morgen wetter sunrise","horizon"],
    ["sunset","Sonnenuntergang","abend sunset","horizon",[true]],
    ["weatherColors","Sonne und Regen","wetter wolke regenschauer rain","partly",[],"spark"],
    ["clearSky","Sonnenschein","sonne klar wetter uv sonnig sun","sun",["warm",1]],
    ["thunderColor","Gewitterwolke","wetter donner blitz regen thunder storm","rain",["thunder"],"spark"],
    ["snowColor","Schneeschauer","wetter schnee frost snow ice","snow",[],"spark"],
    ["crescentNight","Mondnacht","wetter nacht mond sterne moon night","moon",["blue"]],
    ["rainbowSky","Regenbogen","wetter bunt farben rainbow","rainbow",[],"blue"],
    ["sunsetColor","Sonnenuntergang","abend sonne wetter dusk sunset","horizon",[true],"lilac"],
    ["rainLoop","Fallende Regentropfen","regen rain wetter","rain"],
  ],
  "status": [
    ["heart","Herz","heart liebe","heart"],
    ["check","Haken","ok check fertig","check"],
    ["wifi","WLAN","wifi netzwerk signal internet","signal"],
    ["offline","Getrennt","offline getrennt signal störung","signal",[2],"off"],
    ["mail","Brief","mail message nachricht","mail"],
    ["info","Information","info hinweis meldung","info"],
    ["warning","Achtung","warning alarm warnung fehler","warning"],
    ["chart","Verlauf","chart trend diagramm graph","chart"],
    ["up","Pfeil hoch","up steigend pfeil","arrow"],
    ["down","Pfeil runter","down fallend pfeil","arrow",["down"]],
    ["cross","Fehler","fehler error nein","cross"],
    ["circle_ok","Bestätigt","fertig erledigt ok bestätigung","check",[],"aqua"],
    ["connected","Verbunden","link connected status netzwerk","link"],
    ["cloud_off","Cloud getrennt","offline cloud netzwerk","cloud",["metal"],"off"],
    ["pause","Pause","pause stop","pause"],
    ["play","Wiedergabe","play start abspielen","play"],
    ["sync","Synchronisieren","sync refresh refresh status","sync"],
    ["shield","Sicherheit","sicher security alarm","shield"],
    ["movement","Bewegung","motion präsenz bewegungsmelder","person",[true]],
    ["standby","Standby","standby power ruhe","standby"],
    ["wifiColor","WLAN verbunden","netzwerk internet online wlan wifi signal","signal",[],"spark"],
    ["offlineColor","WLAN getrennt","netzwerk internet offline ausfall wifi","signal",[1],"off"],
    ["warningColor","Warnung","alarm ausrufezeichen attention warning","warning",[],"red"],
    ["pulseHeart","Pulsierendes Herz","puls herz heart liebe","heart"],
  ],
  "power": [
    ["battery","Akku","battery strom energie","battery"],
    ["bolt","Blitz","strom energie power lightning","bolt"],
    ["battery_low","Akku niedrig","battery leer niedrig energie","battery",[1,"red"]],
    ["battery_half","Akku halbvoll","battery mittel energie","battery",[2,"gold"]],
    ["battery_full","Akku voll","battery voll strom","battery",[3,"aqua"]],
    ["charge","Lädt","strom laden charge","battery",[2,"green"],"spark"],
    ["solar","Solaranlage","solar pv photovoltaik","solar"],
    ["plug","Stecker","strom energie plug","plug"],
    ["grid","Stromnetz","strom netz grid mast","tower"],
    ["ev","Elektroauto","auto laden ev tesla","car",[true]],
    ["meter","Stromzähler","verbrauch watt strom meter","meter"],
    ["gauge","Leistung","watt power gauge","gauge"],
    ["eco","Sparmodus","eco sparen strom","leaf",[],"spark"],
    ["solarColor","Solaranlage","pv photovoltaik solar energie electricity","solar",[],"spark"],
    ["gridColor","Stromnetz","strom verbrauch electricity power grid","tower",[],"blue"],
    ["evColor","E-Auto lädt","auto elektro ev wallbox fahrzeug charging","car",[true],"spark"],
    ["batteryLowColor","Akku schwach","batterie leer laden battery low","battery",[1,"orange"]],
    ["batteryFullColor","Akku voll","batterie geladen battery full","battery",[3,"green"],"spark"],
    ["chargeLoop","Akku lädt","battery charging blinken","battery"],
  ],
  "home": [
    ["house","Haus","home zuhause","house"],
    ["bulb","Lampe","light licht beleuchtung bulb","bulb"],
    ["outlet","Steckdose","strom outlet plug","outlet"],
    ["door","Tür","door eingang offen geschlossen","door"],
    ["window","Fenster","window offen lüften","window"],
    ["lock","Schloss","lock security alarm verriegelt","lock"],
    ["key","Schlüssel","key zugang schloss","key"],
    ["car","Auto","car fahrzeug garage","car"],
    ["coffee","Kaffee","coffee tasse kueche küche","cup"],
    ["person","Person","person präsent präsenz motion bewegung","person"],
    ["garage","Garage","auto tor garage","garage"],
    ["door_open","Tür offen","tür offen open door","door",[true]],
    ["unlocked","Schloss offen","offen entsperrt lock","lock",[true]],
    ["blind","Rollladen","rolladen jalousie cover","blinds"],
    ["curtain","Vorhang","fenster stoff curtain","blinds",[true]],
    ["lamp","Stehlampe","lampe licht floor lamp","lamp"],
    ["robot","Saugroboter","staubsauger vacuum","robot"],
    ["washer","Waschmaschine","waschen wäsche washer","cabinet",["wash"]],
    ["dryer","Trockner","wäsche dryer trocknen","cabinet",["dryer"]],
    ["dishes","Geschirrspüler","küche spülen dishwasher","cabinet",["dishes"]],
    ["fridge","Kühlschrank","küche kühlschrank fridge","cabinet",["fridge"]],
    ["bed","Bett","schlafzimmer nacht bed sleep","bed"],
    ["bath","Badewanne","bad baden bathtub","bath"],
    ["shower","Dusche","bad wasser shower","shower"],
    ["pet","Pfote","hund katze haustier paw","paw"],
    ["package","Paket","lieferung paket parcel","package"],
    ["tv","Fernseher","tv fernsehen screen","screen"],
    ["tap","Wasserhahn","wasserhahn tap","faucet"],
    ["chair","Sessel","wohnen sessel chair","sofa",[true]],
    ["hotCup","Heisse Tasse","kaffee tee coffee tea","cup",[],"spark"],
    ["lampOnColor","Lampe an","licht lampe schalter licht an bulb","bulb",[true],"spark"],
    ["lampOffColor","Lampe aus","licht lampe schalter bulb off","bulb",[false]],
    ["windowOpenColor","Fenster offen","lüften fenster kontakt window open","window",[true]],
    ["smartPlugColor","Steckdose an","smart plug steckdose schalter socket","plug",[],"green"],
    ["washerColor","Waschmaschine","wäsche haushalt laundry washer","cabinet",["wash"],"blue"],
    ["vacuumColor","Saugroboter","roboter staubsauger reinigen robot vacuum","robot",[],"violet"],
    ["mealColor","Essen ist fertig","kochen küche essen food meal","table"],
    ["doorOpenColor","Tür offen","türe tür offen türkontakt door open","door",[true],"orange"],
    ["lockColor","Abgeschlossen","schloss sicher tür alarm lock security","lock",[],"blue"],
  ],
  "climate": [
    ["drop","Tropfen","wasser feuchte humidity drop","drop"],
    ["air","Luft","co2 air wind lüften","wind",["green"]],
    ["heat","Temperatur","temperature thermometer warm","thermometer"],
    ["fire","Flamme","fire warm hitze heizung","fire"],
    ["fan","Ventilator","fan lüftung luft klima","fan"],
    ["plant","Pflanze","plant garten feuchtigkeit","plant"],
    ["co2","CO₂","co2 kohlendioxid raumluft luft","co2"],
    ["dry","Trockene Luft","feuchte trocken dry","drop",["gold"]],
    ["wet","Hohe Luftfeuchte","wasser feucht humidity","drop",["aqua"]],
    ["ice","Frost","kalt eis ice","ice",[]],
    ["radiator","Heizkörper","heizung radiator wärme","radiator"],
    ["ac","Klimaanlage","kühlung klima air conditioning","ac"],
    ["water","Wasserstand","wasser tank füllstand","tank"],
    ["leaf","Blatt","natur pflanze leaf","leaf"],
    ["valve","Ventil","heizung wasser valve","valve"],
    ["sensor","Messsensor","entität sensor messwert","sensor"],
    ["climateColors","Temperatur","temperatur raumklima thermometer","thermometer",[],"aqua"],
    ["co2Color","CO₂-Messwert","luft luftqualität co2 sensor ppm","co2",[],"pink"],
    ["humidityColor","Luftfeuchte","wasser tropfen feuchte humidity","drop",["blue"],"aqua"],
    ["heatColor","Heizung an","warm heizen thermostat radiator heat","thermometer",[],"warm"],
    ["fanColor","Lüftung","ventilator lüfter fan lüften ventilator","fan",[1]],
  ],
  "time": [
    ["bell","Glocke","bell alarm meldung","bell"],
    ["music","Musik","music audio ton note","music"],
    ["speaker","Lautsprecher","speaker audio volume lautstärke","speaker"],
    ["mute","Stumm","mute lautlos audio volume","speaker",[true]],
    ["timer","Timer","time dauer uhr countdown","clock"],
    ["calendar","Kalender","calendar datum termine zeitplan","calendar"],
    ["hourglass","Sanduhr","timer warten hourglass","hourglass"],
    ["alarm","Wecker","wecker alarm zeit","clock",["gold"],"spark"],
    ["date","Datum","datum tag calendar","calendar",["lilac"]],
    ["headphones","Kopfhörer","musik audio headphones","headphones"],
    ["radio","Radio","radio sender audio","radio"],
    ["mic","Mikrofon","microphone mikrofon audio assist","mic"],
    ["drum","Trommel","musik percussion ton","drum"],
    ["speaker_wave","Ton aktiv","lautstärke audio signal","speaker",[],"aqua"],
    ["left_arrow","Pfeil links","zurück pfeil left","arrow",["left"]],
    ["right_arrow","Pfeil rechts","weiter pfeil right","arrow",["right"]],
    ["bellColor","Benachrichtigung","glocke alarm meldung notice bell","bell",[],"spark"],
    ["movieColor","Filmabend","kino media film tv netflix movie","movie"],
    ["musicColor","Musik spielt","musik audio radio play note","music",[],"pink"],
  ],
  "rooms": [
    ["homeLivingRoom","Wohnzimmer","wohnen wohnung sitzecke sofa lampe living room lounge","sofa",[],"aqua"],
    ["homeBedroom","Schlafzimmer","schlafen bett nacht bedroom room","bed",[],"lilac"],
    ["homeKitchen","Küche","kueche kochen herd küchenzeile kitchen room","cooktop",[],"warm"],
    ["homeBathroom","Badezimmer","bad badewanne wasser bathroom bath room","bath",[],"blue"],
    ["homeOffice","Arbeitszimmer","büro buero schreibtisch homeoffice office room arbeit","table",[true],"aqua"],
    ["homeHallway","Flur","gang korridor eingang diele hallway corridor room","door",[],"blue"],
    ["homeKidsRoom","Kinderzimmer","kinder baby spielzimmer spielzeug kids playroom room","bed",[true],"pink"],
    ["homeDiningRoom","Esszimmer","esstisch essen speisen dining room wohnen","table",[],"gold"],
    ["homeLaundryRoom","Waschküche","waschkueche waschraum wäsche hauswirtschaft laundry room","cabinet",["wash"],"aqua"],
    ["homeBalcony","Balkon","loggia terrasse balkonpflanze balcony terrace","plant",[],"gold"],
    ["homeGarage","Garage","stellplatz parkplatz garagentor auto garage car","garage",[],"aqua"],
    ["homeCellar","Keller","untergeschoss treppe lager basement cellar","cabinet",["fridge"],"violet"],
    ["homeGarden","Garten","pflanzen aussen beet blumen yard garden","plant",[],"aqua"],
    ["homeEntrance","Eingang","haustür haustuere wohnungstür eingangstür entry entrance door","house",["aqua","cobalt"]],
  ],
  "furniture": [
    ["homeSofa","Sofa","couch wohnzimmer sitzmöbel moebel couch living","sofa"],
    ["homeArmchair","Sessel","sitz lesesessel wohnzimmer möbel moebel armchair","sofa",[true],"lilac"],
    ["homeBed","Bett","schlafzimmer schlafen doppelbett möbel moebel bed","bed",[],"blue"],
    ["homeBunkBed","Etagenbett","hochbett kinderzimmer schlafen möbel moebel bunk bed","bed",[true]],
    ["homeDiningTable","Esstisch","tisch esszimmer möbel moebel dining table","table",[],"blue"],
    ["homeDesk","Schreibtisch","arbeit arbeitszimmer büro buero möbel moebel desk","table",[true]],
    ["homeChair","Stuhl","sitzen sitzmöbel moebel esszimmer chair","sofa",[true],"green"],
    ["homeWardrobe","Kleiderschrank","schrank kleider ankleide möbel moebel wardrobe","cabinet",["wardrobe"]],
    ["homeBookshelf","Bücherregal","bücher buecher regal möbel moebel bookshelf","shelf"],
    ["homeDresser","Kommode","schublade sideboard wohnzimmer möbel moebel dresser","shelf",[false]],
    ["homeNightstand","Nachttisch","nachtkästchen beistelltisch möbel moebel nightstand","lamp",[],"lilac"],
    ["homeFloorLamp","Stehlampe","leuchte licht lampen wohnzimmer möbel moebel floor lamp","lamp",[],"warm"],
    ["homePendant","Hängeleuchte","haengeleuchte pendelleuchte deckenlampe licht wohnzimmer ceiling lamp","lamp",[true]],
    ["homeMirror","Spiegel","bad badezimmer garderobe möbel moebel mirror","mirror"],
    ["homeRug","Teppich","läufer laeufer deko wohnzimmer möbel moebel carpet rug","rug"],
    ["homePlantPot","Zimmerpflanze","pflanze blumentopf wohnung grün moebel indoor plant","plant",[],"violet"],
  ],
  "smart-home": [
    ["homeSmartHub","Smart-Home-Zentrale","smart home hub gateway bridge home assistant netzwerk","sensor",["blue"]],
    ["homeMotionSensor","Bewegungsmelder","bewegung pir sensor automation motion movement","sensor",["gold"]],
    ["homePresenceSensor","Präsenzsensor","praesenz anwesenheit bewegung mmwave presence sensor","person",[],"green"],
    ["homeDoorContact","Türkontakt","tuerkontakt magnetsensor reed tür offen geschlossen door contact","door",[],"green"],
    ["homeWindowContact","Fensterkontakt","lüften lueften magnetsensor fenster window contact","window",[],"green"],
    ["homeSmartLock","Smartes Türschloss","schloss smart lock haustür sicherheit verriegelt","lock",[],"aqua"],
    ["homeSmartSwitch","Smarter Lichtschalter","schalter licht smart switch wandschalter","switch"],
    ["homeDimmer","Licht dimmen","dimmer helligkeit dimmen beleuchtung smart light","switch",["gold"],"spark"],
    ["homeBlinds","Jalousie","lamellen sonnenschutz rolladen rollladen blinds shade","blinds",[],"aqua"],
    ["homeRollerShutter","Rollladen","rolladen rollo beschattung raffstore roller shutter","blinds",[],"gold"],
    ["homeSecurityCamera","Überwachungskamera","ueberwachung kamera video klingel sicherheit camera cctv","camera"],
    ["homeVideoDoorbell","Videoklingel","haustür klingel kamera video tür Türklingel doorbell","camera",[],"aqua"],
    ["homeSmokeAlarm","Rauchmelder","rauch feuer brandschutz alarm smoke detector","sensor",["red"],"red"],
    ["homeLeakSensor","Wassermelder","leck leckage wasser sensor boden water leak flood","drop",[],"red"],
    ["homeTemperatureSensor","Temperatursensor","thermometer temperatur warm kalt raumklima smart sensor","thermometer",[],"blue"],
    ["homeThermostat","Thermostat","regler heizung temperatur sollwert climate heating thermostat","gauge",[],"orange"],
    ["homeRgbStrip","LED-Streifen","rgb licht led strip beleuchtung farbe light strip","strip"],
  ],
  "household": [
    ["homeFridge","Kühlschrank","kuehlschrank kühlen gefrierschrank haushalt fridge fridge freezer","cabinet",["fridge"],"blue"],
    ["homeOven","Backofen","ofen backen küche haushalt oven bake","cabinet",["oven"]],
    ["homeInduction","Induktionsfeld","herd kochfeld kochen küche stove cooktop","cooktop"],
    ["homeMicrowave","Mikrowelle","küche kochen erwärmen haushalt microwave","cabinet",["microwave"],"lilac"],
    ["homeDishwasher","Geschirrspüler","spülmaschine spuelmaschine geschirr haushalt dishwasher","cabinet",["dishes"],"aqua"],
    ["homeDryer","Wäschetrockner","waeschetrockner tumbler trockner wäsche haushalt dryer","cabinet",["dryer"],"orange"],
    ["homeCoffeeMachine","Kaffeemaschine","espresso kaffee barista küche coffee machine","cup",[],"metal"],
    ["homeKettle","Wasserkocher","tee wasser kochen küche kettle tea","cup",[false],"aqua"],
    ["homeAirPurifier","Luftreiniger","luft luftqualität filter haushalt air purifier","fan",[],"green"],
    ["homeDehumidifier","Luftentfeuchter","feuchte keller wasser raumklima dehumidifier","tank",[4],"aqua"],
    ["homeMeter","Stromzähler","stromzaehler energie verbrauch leistung energie meter power","meter",[],"blue"],
    ["homeHandVacuum","Akkustaubsauger","staubsauger saugen putzen reinigen haushalt vacuum","vacuum"],
  ],
};

const animation = {
  "motion-rain": [
    "rain",
    150,
    [
      [
        "rain",
        0
      ],
      [
        "rain",
        1
      ],
      [
        "rain",
        2
      ]
    ]
  ],
  "motion-solar": [
    "sun",
    160,
    [
      [
        "gold",
        0
      ],
      [
        "gold",
        1
      ],
      [
        "gold",
        2
      ]
    ]
  ],
  "motion-signal": [
    "signal",
    160,
    [
      [
        1
      ],
      [
        2
      ],
      [
        3
      ],
      [
        0
      ]
    ]
  ],
  "motion-hourglass": [
    "hourglass",
    210,
    [
      [
        0
      ],
      [
        1
      ],
      [
        2
      ],
      [
        3
      ]
    ]
  ],
  "motion-equalizer": [
    "equalizer",
    150,
    [
      [
        0
      ],
      [
        1
      ],
      [
        2
      ],
      [
        3
      ],
      [
        4
      ]
    ]
  ],
  "chargeLoop": [
    "battery",
    340,
    [
      [
        1,
        "red"
      ],
      [
        2,
        "gold"
      ],
      [
        3,
        "green"
      ]
    ]
  ],
  "pulseHeart": [
    "heart",
    440,
    [
      [
        false
      ],
      [
        true
      ]
    ]
  ],
  "rainLoop": [
    "rain",
    220,
    [
      [
        "downpour",
        0
      ],
      [
        "downpour",
        1
      ],
      [
        "downpour",
        2
      ]
    ]
  ]
};
const sizes = [6, 8, 12];
const sharedMotifs = {
  air: "air", heat: "temperature", drop: "water", sun: "sun", battery: "battery",
  bolt: "bolt", rain: "rain", moon: "moon", wifi: "wifi", house: "home", door: "door", movement: "motion",
  lock: "lock", light: "bulb", music: "music", calendar: "calendar", homeBathroom: "bath", homeBedroom: "bed",
  homeSecurityCamera: "camera", homeDishwasher: "dishwasher", homeKitchen: "kitchen",
  homeGarden: "sprout",
};

export const smallStatusIcons = new Set(["check", "bolt", "up", "down", "left_arrow", "right_arrow", "cross", "minus", "plus"]);
export const featuredIcons = ["sun", "heat", "calendar", "music", "battery", "bolt", "door", "drop", "rain", "house", "wifi", "moon", "check"];
let sharedIcons = {};
let sharedRequest;

export function loadSharedOfflineIcons() {
  sharedRequest ??= fetch(new URL("./template-icon-art.json", import.meta.url)).then((response) => {
    if (!response.ok) throw new Error("Icon artwork unavailable");
    return response.json();
  }).then((source) => {
    sharedIcons = Object.fromEntries(Object.entries(sharedMotifs).filter(([, motif]) => source[motif]).map(([key, motif]) => {
      const art = source[motif];
      const colours = { "#": parseInt(art.main.slice(1), 16), "+": parseInt(art.accent.slice(1), 16), ".": null };
      const variants = Object.fromEntries(Object.entries(art.sizes).map(([size, rows]) => [size, {
        width: Number(size), height: Number(size),
        pixels: Array.from(rows.join(""), (pixel) => colours[pixel]),
      }]));
      return [key, variants];
    }));
    prepareLibrary();
  }).catch(() => { sharedRequest = null; });
  return sharedRequest;
}

function renderSize(key, motif, size, args, badge) {
  const loop = animation[key];
  if (!loop) return { width: size, height: size, pixels: paintMotif(motif, size, args, badge) };
  const [, delay_ms, phases] = loop;
  const frames = phases.map((phase) => ({ pixels: paintMotif(motif, size, phase), delay_ms }));
  return { width: size, height: size, pixels: frames[0].pixels, frames };
}

const prepared = Object.entries(catalog).flatMap(([category, icons]) =>
  icons.map(([key, title, tags, motif, args = [], badge = null]) => {
    const variants = Object.fromEntries(sizes.map((size) => [size, renderSize(key, motif, size, args, badge)]));
    return [key, title, { ...variants[8], variants, category, tags, source: "" }];
  }));

export const homeIconCategories = ["rooms", "furniture", "smart-home", "household"];
export let offlineIcons;
function prepareLibrary() {
  offlineIcons = Object.fromEntries(prepared.map(([key, title, item]) => {
    const variants = { ...item.variants, ...sharedIcons[key] };
    return [key, { ...item, ...variants[8], variants, name: tr(title) }];
  }));
}
onLanguageChange(prepareLibrary);

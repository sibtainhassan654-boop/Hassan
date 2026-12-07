import type {EpisodeStrings, Language, TourMode, TripLength} from '../../src/types';

const hooks: Record<Language, Record<TourMode, string>> = {
  en: {
    classic: 'Only have {len} in {city}? Follow this route.',
    'hidden-gems': 'Skip the crowds: {city}’s hidden gems in {len}.',
    photography: 'The most photogenic walk in {city}. Save it for golden hour.',
    christmas: '{city} at Christmas: the perfect festive walk.',
    budget: '{city} in {len} – almost entirely for free.',
  },
  de: {
    classic: 'Nur {len} in {city}? Folge dieser Route.',
    'hidden-gems': '{city} abseits der Massen: versteckte Juwelen in {len}.',
    photography: 'Der fotogenste Spaziergang durch {city}. Perfekt zur goldenen Stunde.',
    christmas: '{city} zur Weihnachtszeit: der perfekte Rundgang.',
    budget: '{city} in {len} – fast komplett kostenlos.',
  },
};

const lenText: Record<Language, Record<TripLength, string>> = {
  en: {'half-day': 'half a day', 'one-day': 'one day', 'two-day': 'two days'},
  de: {'half-day': 'einen halben Tag', 'one-day': 'einen Tag', 'two-day': 'zwei Tage'},
};

const titles: Record<Language, Record<TourMode, string>> = {
  en: {classic: 'Walking Route', 'hidden-gems': 'Hidden Gems', photography: 'Photo Walk', christmas: 'Christmas Walk', budget: 'Budget Walk'},
  de: {classic: 'Stadtrundgang', 'hidden-gems': 'Geheimtipps', photography: 'Foto-Tour', christmas: 'Weihnachtsrundgang', budget: 'Spar-Tour'},
};

export function buildStrings(lang: Language, mode: TourMode, length: TripLength, city: string): EpisodeStrings {
  const hook = hooks[lang][mode].replace('{city}', city).replace('{len}', lenText[lang][length]);
  if (lang === 'de') {
    return {
      hook,
      title: titles.de[mode],
      subtitle: '',
      cta: 'Speichere diese Route für deine nächste Deutschlandreise.',
      start: 'Start',
      stop: 'Stopp',
      walked: 'Gelaufen',
      minutes: 'Min',
      free: 'Eintritt frei',
      paid: 'Eintritt',
      unknownEntry: 'Eintritt vor Ort prüfen',
      visit: 'Dauer',
      summaryTitle: `${city} an ${length === 'two-day' ? 'zwei Tagen' : length === 'half-day' ? 'einem halben Tag' : 'einem Tag'}`,
      totalStops: 'Stopps',
      totalDistance: 'Strecke',
      walkingTime: 'Gehzeit',
      tripDuration: 'Gesamtdauer',
      budget: 'Budget',
      photoSpots: 'Beste Fotospots',
      routeOverview: 'Die komplette Route',
      day: 'Tag',
      feesNote: 'Nur geprüfte Eintritte.',
      foodNote: 'Essen: grobe Schätzung.',
    };
  }
  return {
    hook,
    title: titles.en[mode],
    subtitle: '',
    cta: 'Save this itinerary for your next Germany trip.',
    start: 'Start',
    stop: 'Stop',
    walked: 'Walked',
    minutes: 'min',
    free: 'Free entry',
    paid: 'Entry',
    unknownEntry: 'Check entry on site',
    visit: 'Visit',
    summaryTitle: `${city} in ${lenText.en[length]}`,
    totalStops: 'Stops',
    totalDistance: 'Distance',
    walkingTime: 'Walking time',
    tripDuration: 'Total trip',
    budget: 'Budget',
    photoSpots: 'Best photo spots',
    routeOverview: 'The complete route',
    day: 'Day',
    feesNote: 'Only verified entry fees.',
    foodNote: 'Food: rough estimate.',
  };
}

const kindLabel: Record<Language, Record<string, string>> = {
  en: {
    townhall: 'Historic Town Hall',
    church: 'Church',
    castle: 'Castle',
    museum: 'Museum',
    square: 'Town Square',
    gate: 'Medieval Town Gate',
    tower: 'Historic Tower',
    viewpoint: 'Viewpoint',
    park: 'Park',
    historic: 'Historic Landmark',
    attraction: 'Landmark',
    fountain: 'Fountain',
    bridge: 'Bridge',
    christmas: 'Christmas Market',
    market: 'Market Square',
    monument: 'Monument',
    artwork: 'Public Art',
    other: 'Landmark',
    start: 'Main Railway Station',
  },
  de: {
    townhall: 'Historisches Rathaus',
    church: 'Kirche',
    castle: 'Burg & Schloss',
    museum: 'Museum',
    square: 'Platz',
    gate: 'Stadttor',
    tower: 'Historischer Turm',
    viewpoint: 'Aussichtspunkt',
    park: 'Park',
    historic: 'Wahrzeichen',
    attraction: 'Sehenswürdigkeit',
    fountain: 'Brunnen',
    bridge: 'Brücke',
    christmas: 'Weihnachtsmarkt',
    market: 'Marktplatz',
    monument: 'Denkmal',
    artwork: 'Kunstwerk',
    other: 'Sehenswürdigkeit',
    start: 'Hauptbahnhof',
  },
};

export const categoryLabel = (lang: Language, kind: string, year?: number) => {
  const base = kindLabel[lang][kind] ?? kindLabel[lang].other;
  return year && year > 800 && year < 1950 ? `${base} · ${year}` : base;
};

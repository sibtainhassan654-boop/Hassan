// Shared data model: produced by the pipeline (pipeline/), consumed by the video (src/).
// Everything here is plain JSON so it can be passed as Remotion input props.

export type LngLat = [number, number]; // [longitude, latitude] (GeoJSON order)

export type Language = 'en' | 'de';

export type TourMode =
  | 'classic'
  | 'hidden-gems'
  | 'photography'
  | 'christmas'
  | 'budget';

export type TripLength = 'half-day' | 'one-day' | 'two-day';

export interface SourceRef {
  label: string; // e.g. "Wikipedia (en): Weiden in der Oberpfalz"
  url: string;
  retrieved: string; // ISO date
}

export interface PhotoCredit {
  /** Path relative to /public, e.g. "episodes/weiden/photos/03.jpg" */
  file: string;
  title: string; // Commons file title, e.g. "File:Weiden Rathaus.jpg"
  artist: string; // plain text, HTML stripped
  license: string; // short name, e.g. "CC BY-SA 4.0"
  licenseUrl?: string;
  sourceUrl: string; // Commons file description page
  attributionRequired: boolean;
  width: number;
  height: number;
  /** Which part of a tall photo the card shows: 0 = top, 50 = middle (default), 100 = bottom */
  focusY?: number;
}

export type EntryStatus = 'free' | 'paid' | 'unknown';

export interface EntryInfo {
  status: EntryStatus;
  /** Human text, e.g. "€4 adults" – only when verified. */
  price?: string;
  /** Numeric adult price in EUR used for the budget (verified only). */
  priceEur?: number;
  note?: string;
  source?: SourceRef;
}

export interface Stop {
  id: string;
  /** 0 = start (railway station); 1..n = attractions/food */
  number: number;
  kind: 'start' | 'sight' | 'food' | 'end';
  name: string;
  localName?: string;
  coord: LngLat;
  /** Short category label, e.g. "Town Hall · 1545" */
  category: string;
  fact?: string;
  /** Shorter wording of `fact` for the narrator; the card always shows `fact`. */
  spokenFact?: string;
  factSource?: SourceRef;
  visitMinutes: number;
  entry?: EntryInfo;
  openingHours?: string;
  openingHoursSource?: SourceRef;
  photo?: PhotoCredit;
  /** Own footage shown muted on the card in place of the photo */
  clip?: {file: string};
  photoSpot?: boolean;
  photoTip?: string;
  osm?: {type: string; id: number};
  wikidata?: string;
  /** Day number for two-day itineraries */
  day?: number;
}

export interface Leg {
  from: number; // index into stops[]
  to: number;
  coords: LngLat[];
  distanceM: number;
  durationS: number;
  provider: string;
}

export interface Totals {
  stops: number;
  distanceM: number;
  walkMinutes: number;
  visitMinutes: number;
  tripMinutes: number;
  entryFeesEur: number;
  /** Count of stops whose fee could not be verified */
  unverifiedFees: number;
  foodEstimateEur?: [number, number];
}

export interface EpisodeStrings {
  hook: string;
  title: string;
  subtitle: string;
  cta: string;
  /** Own line for the route overview (voice, screen, subtitles). Without it the standard line is used. */
  overview?: string;
  start: string;
  stop: string;
  walked: string;
  minutes: string;
  free: string;
  paid: string;
  unknownEntry: string;
  visit: string;
  summaryTitle: string;
  totalStops: string;
  totalDistance: string;
  walkingTime: string;
  tripDuration: string;
  budget: string;
  photoSpots: string;
  routeOverview: string;
  day: string;
  feesNote: string;
  foodNote: string;
}

export interface EpisodeData {
  slug: string;
  city: string;
  cityLocal: string;
  region: string;
  language: Language;
  mode: TourMode;
  length: TripLength;
  center: LngLat;
  bbox: [number, number, number, number]; // w,s,e,n of route
  /** Path relative to /public of the local tile pyramid ({z}/{x}/{y}.pbf appended) */
  tilesPath: string;
  tilesMaxZoom: number;
  glyphsPath: string;
  stops: Stop[];
  legs: Leg[];
  totals: Totals;
  strings: EpisodeStrings;
  attribution: {map: string; routing: string; photos: string};
  /** Target duration in seconds (60–90). */
  targetSeconds: number;
  generatedAt: string;
  /** Measured length (s) of every spoken line. When set, scene lengths follow the voice. */
  speech?: SpeechTiming;
  narration?: {file: string; engine?: string; segments: {startFrame: number; text: string}[]};
}

/** Seconds of speech per line; 0 = nothing is spoken there. `heads`/`facts` are indexed by leg. */
export interface SpeechTiming {
  hook: number;
  start: number;
  heads: number[];
  facts: number[];
  overview: number;
  stats: number;
  cta: number;
}

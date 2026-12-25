// "Night Gold" visual identity – one place to rebrand the whole series.
export const theme = {
  gold: '#F4C15D',
  goldBright: '#FFD982',
  goldDeep: '#C8922E',
  ink: '#070B14',
  navy: '#0B1322',
  panel: 'rgba(9, 14, 26, 0.82)',
  panelBorder: 'rgba(244, 193, 93, 0.28)',
  text: '#F5F1E8',
  textDim: '#A9B2C6',
  fontDisplay: '"Playfair Display Variable", Georgia, serif',
  fontBody: '"Inter Variable", "Helvetica Neue", Arial, sans-serif',
  map: {
    background: '#0B1426',
    sky: '#0C1628',
    horizon: '#1B2A44',
    residential: '#0F192D',
    park: '#12302F',
    water: '#14406B',
    waterLabel: '#4D7BA8',
    rail: '#3A4766',
    path: '#33415F',
    roadCasing: '#080D18',
    roadMinor: '#2A3752',
    roadMajor: '#3A4A6C',
    label: '#95A2C0',
    buildingLow: '#2B3550',
    buildingMid: '#36435F',
    buildingHigh: '#46557A',
    route: '#FFD36B',
    routeGlow: '#F4B43C',
  },
};

/**
 * What every phone really shows of a 1080 x 1920 short. Tall phones crop about 45 px on each
 * side; the apps cover the top 270 px (back, search), the right 160 px (like, comment, share)
 * and everything below y = 1450 (channel name, title, buttons).
 */
export const safe = {top: 296, bottom: 490, left: 84, right: 176};

/** Written into every finished video, so an episode made with older margins can be recognised. */
export const layoutTag = `safe-area ${safe.top}/${safe.bottom}/${safe.left}/${safe.right}`;

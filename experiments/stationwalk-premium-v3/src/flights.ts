import type {Flight} from './three/MapFlight';
/** Nuremberg, station to castle. Metres from 11.0785 E, 49.4520 N. Camera: seconds, x, y, height, target x, y, height, angle. */
export const nuernberg: Flight = {
  seconds: 6.5,
  camera: [[0, 640, -1330, 400, 90, -420, 0, 44], [1.6, 420, -760, 330, -20, 60, 0, 44], [3.3, 170, -20, 230, -120, 480, 0, 45], [4.6, 10, 470, 120, -160, 652, 14, 48], [5.45, -58, 598, 30, -142, 646, 15, 54], [6.0, -79, 612, 8, -140, 641, 15, 58], [6.5, -88, 615, 2.1, -139, 637, 14, 62]],
  route: [[0, 0.02], [0.4, 0.04], [2.2, 0.42], [4.3, 0.93], [4.9, 1]], width: [[0, 15], [3, 9], [4.6, 5], [5.6, 2.4], [6.5, 1.5]],
  highlight: {x: -190, y: 664, rx: 130, ry: 48, deg: -8, from: 3.3, to: 4.5, rest: 0.16, restFrom: 5.0}, uplight: [-122, 634, 3],
  destination: {name: 'Nuremberg Castle', at: [-190, 655], height: 40},
  labels: [{name: 'St. Lawrence', at: [11, -111.3], height: 60, from: 0.9, to: 2.4}, {name: 'St. Sebaldus', at: [-149.4, 365], height: 50, from: 2.1, to: 3.5}, {name: 'Nuremberg Castle', at: [-165, 660], height: 48, from: 3.5, to: 5.2}],
};

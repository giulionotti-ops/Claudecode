import * as K from '../../engine/kit.js';
import * as M from '../../engine/kit_more.js';
import { wren, sporeling } from './cast.js';
export const SHEET = {
  title: 'Survivor in the ruins · cast & props',
  cast: [{ name: 'Wren (scavenger)', make: wren }, { name: 'Sporeling (infected)', make: sporeling },
    { name: 'stray dog', make: () => M.critter({ fur: '#7a6a5a', belly: '#c9b89a', ear: 'up', tail: 'down', face: 'neutral' }) }],
  props: [['wrecked car', () => M.car('#8a4a32')], ['supply crate', () => M.crate(1.4, '#6a7a4a')], ['overgrown tree', () => K.tree(5, '#5f8a3a')],
    ['warning sign', () => M.sign('KEEP OUT', '#e8742c', '#1d1d1d')]].map(([name, make]) => ({ name, make })),
  palette: ['#4f6b3a', '#e8742c', '#c74b3a', '#8a6a3a', '#8f9a7a', '#d7ff5a', '#e9925a', '#5a4a8a', '#7a6e66', '#5a5856'],
};

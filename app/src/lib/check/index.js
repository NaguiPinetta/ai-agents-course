// Browser checks registry: lesson slug -> [{ after, k: 'input', title, prompt, validator, args, placeholder, sample, wrong }].
// Python exercises are separate files in exercises/ (format.js). Local checks are in dispatch/check/ (Python).
import * as m00 from './modules/m00.js';
import * as m01 from './modules/m01.js';
import * as m02 from './modules/m02.js';
import * as m03 from './modules/m03.js';
import * as m04 from './modules/m04.js';
import * as m05 from './modules/m05.js';
import * as m06 from './modules/m06.js';
import * as m07 from './modules/m07.js';
import * as m08 from './modules/m08.js';
import * as m09 from './modules/m09.js';
import * as m10 from './modules/m10.js';
import * as m11 from './modules/m11.js';
import * as m12 from './modules/m12.js';
import * as m13 from './modules/m13.js';
import * as m14 from './modules/m14.js';
import * as m15 from './modules/m15.js';

const ALL = [m00, m01, m02, m03, m04, m05, m06, m07, m08, m09, m10, m11, m12, m13, m14, m15];
export const BROWSER = Object.assign({}, ...ALL.map((m) => m.browser || {}));

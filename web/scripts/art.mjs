// Original Paris panorama. All geometry is local; no map or image service.
import { writeFileSync } from 'node:fs'
let seed = 17
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join('')
const rect = (x, y, w, h, c, rx = 0) =>
  '<rect x="' +
  x +
  '" y="' +
  y +
  '" width="' +
  w +
  '" height="' +
  h +
  '" rx="' +
  rx +
  '" fill="' +
  c +
  '"/>'
const circle = (x, y, r, c) =>
  '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + c + '"/>'
const path = (d, c, s = 'none', w = 1) =>
  '<path d="' +
  d +
  '" fill="' +
  c +
  '" stroke="' +
  s +
  '" stroke-width="' +
  w +
  '"/>'
const g = (x, y, k, v) =>
  '<g transform="translate(' + x + ' ' + y + ') scale(' + k + ')">' + v + '</g>'
function house(x, y, w, h, body, shade, roof, window, trim, rows = 4) {
  const n = Math.floor(w / 11)
  return g(
    x,
    y,
    1,
    rect(0, 0, w, h, body) +
      rect(w * 0.77, 0, w * 0.23, h, shade) +
      rect(w * 0.25, -20, 4, 14, roof) +
      rect(w * 0.27, -21, 5, 3, shade) +
      rect(w * 0.68, -18, 3, 13, roof) +
      path('M-3 0L3 -13H' + (w - 7) + 'L' + (w + 2) + ' 0Z', roof) +
      repeat(n - 1, (i) =>
        g(
          (i * (w - 6)) / (n - 1) + 6,
          -8,
          1,
          rect(0, 0, 4, 6, shade) +
            rect(1, 1, 2, 5, window) +
            path('M-1 0L2 -3L5 0Z', trim),
        ),
      ) +
      repeat(rows, (j) =>
        g(
          0,
          3 + j * 13,
          1,
          repeat(n, (i) => {
            let t = 4 + (i * (w - 5)) / n
            return (
              rect(t - 1, 0, 5, 9, trim) +
              rect(t, 1, 3, 7, rand() < 0.16 ? '#ffcd9d' : window) +
              rect(t + 1, 1, 0.6, 7, shade)
            )
          }) +
            (j % 2
              ? ''
              : rect(-1, 6, w + 2, 1.1, roof) +
                rect(-1, 9, w + 2, 1.4, roof) +
                repeat(Math.floor(w / 2), (i) =>
                  rect(i * 2, 7, 0.6, 2, window),
                )),
        ),
      ) +
      rect(-2, -1, w + 4, 2, trim),
  )
}
function tree(x, y, s, c, bright) {
  return g(
    x,
    y,
    s,
    rect(-1, -19, 2, 19, '#594482') +
      circle(0, -24, 11, c) +
      circle(1, -34, 8, c) +
      circle(-6, -27, 6, bright) +
      circle(4, -22, 9, c) +
      circle(-3, -34, 5, bright) +
      path('M0 0V-26m0 14l-6-10m6 5l5-8', 'none', '#534481', 1.2),
  )
}
const roofline = repeat(27, (i) => {
  let h = Math.floor(rand() * 21)
  return house(
    26 + i * 23,
    213 - h,
    31,
    45,
    '#c7bbe9',
    '#b4a7da',
    '#a298d8',
    '#a69bdd',
    '#d6c9eb',
    2,
  )
})
function dome(x, y, k) {
  return g(
    x,
    y,
    k,
    rect(-14, 0, 28, 30, '#b3a5de') +
      path('M-15 0Q-16 -23 -2 -32L0 -37L2 -32Q16 -23 15 0', '#a095d8') +
      path('M-11 0Q-12 -22 0 -33L-3 0', '#d3c5eb') +
      rect(-1, -42, 2, 11, '#8179bc') +
      rect(-3, -39, 6, 1, '#8179bc') +
      repeat(4, (i) => rect(-11 + i * 6, 5, 3, 13, '#8376b5', 1.5)) +
      rect(-16, 0, 32, 2, '#efe2ed'),
  )
}
const eiffel =
  '<defs><g id="leg">' +
  path(
    'M-2 2C-2 54 -11 130 -58 195H-36Q-25 168 0 165V157H-14L-11 142H0V135H-9Q-2 76 1 4Z',
    '#695294',
  ) +
  path(
    'M-4 60L-7 80L-3 70L-13 104L-7 92L-19 122L-10 112L-24 136L-12 124M-26 144L-16 155L-31 154L-24 165L-38 165L-33 175L-46 177L-40 185L-52 188M-4 56L-4 75L-9 87L-6 97L-15 106L-11 119L-22 130L-14 135',
    'none',
    '#cfb7d0',
    1.6,
  ) +
  path('M-2 32Q-11 143 -58 196M-3 72Q-9 140 -22 162', 'none', '#4f417e', 1.5) +
  path('M-1 19Q-8 131 -52 195', 'none', '#f1b6ab', 1.5) +
  '</g></defs>' +
  '<use href="#leg"/><use href="#leg" transform="scale(-1 1)"/>' +
  rect(-1, -10, 2, 18, '#4c427b') +
  rect(-3, 1, 6, 15, '#65518d') +
  rect(-6, 13, 12, 4, '#42376e') +
  rect(-6, 12, 12, 1, '#febba2') +
  rect(-17, 96, 34, 6, '#4c3a78') +
  rect(-18, 94, 36, 2, '#886cab') +
  rect(-28, 136, 56, 7, '#40356c') +
  rect(-30, 134, 60, 2, '#8268a5') +
  path('M-36 192Q0 126 36 192', 'none', '#554379', 3) +
  repeat(12, (i) => rect(-24 + i * 4.2, 137, 2, 3, '#ecb8b2')) +
  repeat(7, (i) => rect(-13 + i * 4, 96, 2, 3, '#e6bbb6'))
const bridge =
  rect(50, 232, 580, 7, '#756497') +
  repeat(6, (i) =>
    g(
      22 + i * 107,
      238,
      1,
      path('M0 0H107V31H100C97 1 12 1 8 31H0Z', '#7e6aab') +
        path('M7 29C12 -2 96 -2 101 29', 'none', '#514776', 5) +
        rect(-4, 22, 17, 10, '#65548e') +
        rect(-5, 21, 19, 3, '#dfafba'),
    ),
  ) +
  rect(12, 230, 610, 2, '#f3bcc0') +
  rect(12, 225, 610, 1, '#766198') +
  repeat(116, (i) => rect(15 + i * 5, 226, 1, 4, '#8779ab')) +
  repeat(7, (i) =>
    g(
      26 + 107 * i,
      230,
      1,
      rect(0, -19, 1.7, 19, '#433864') +
        rect(-1, -22, 4, 6, '#4f4176', 1) +
        rect(0, -21, 2, 4, '#fff2c3') +
        path('M-2 -22L1 -26L4 -22Z', '#4f4176'),
    ),
  )
const panorama =
  '<svg viewBox="0 0 620 310" xmlns="http://www.w3.org/2000/svg"><defs>' +
  '<linearGradient id="sky" x2="0.05" y2="1"><stop stop-color="#dddafa"/><stop offset=".46" stop-color="#f8e3ee"/><stop offset=".74" stop-color="#ffcdba"/></linearGradient>' +
  '<linearGradient id="fade"><stop stop-color="#edebfe"/><stop offset=".33" stop-color="#edebfe" stop-opacity="0"/></linearGradient>' +
  '<linearGradient id="water" x2="0" y2="1"><stop stop-color="#d9c4e7"/><stop offset="1" stop-color="#aeaceb"/></linearGradient></defs>' +
  rect(0, 0, 620, 310, 'url(#sky)') +
  circle(435, 112, 59, '#ffb18e') +
  repeat(7, (i) =>
    g(
      [110, 435, 340, 185, 541, 383, 101][i],
      [76, 82, 125, 132, 47, 146, 153][i],
      0.6 + rand() * 0.65,
      path(
        'M-56 0C-44 -3 -20 -6 -11 -5Q-4 -15 12 -9Q16 -14 30 -5Q50 -6 70 0Z',
        '#fff7f9',
      ),
    ),
  ) +
  path('M0 180Q144 140 259 180C419 203 485 116 640 165V230H0Z', '#d4c7ed') +
  dome(216, 149, 0.9) +
  dome(196, 162, 0.56) +
  dome(237, 162, 0.57) +
  rect(186, 168, 60, 29, '#c1b2e3') +
  path('M188 191L215 154L242 191Z', '#ad9dd9') +
  circle(215, 175, 5, '#e4d8ee') +
  repeat(35, (i) => rect(12 + i * 18, 178 + rand() * 12, 24, 51, '#c3b4e5')) +
  roofline +
  g(363, 32, 1, eiffel) +
  house(
    92,
    185,
    50,
    64,
    '#ffd5ba',
    '#e3adbd',
    '#9487c2',
    '#665e9e',
    '#f2d5d9',
  ) +
  house(
    146,
    198,
    45,
    46,
    '#ded1e9',
    '#ccacd1',
    '#8171b2',
    '#8273b6',
    '#ffeee9',
  ) +
  house(
    452,
    174,
    56,
    70,
    '#ffdbc4',
    '#c9a9c5',
    '#6d629f',
    '#696391',
    '#f9decf',
  ) +
  house(
    502,
    158,
    50,
    90,
    '#ecc2bd',
    '#d19daf',
    '#70639f',
    '#706094',
    '#ffdec8',
    6,
  ) +
  house(
    553,
    127,
    82,
    124,
    '#ffddbd',
    '#dbabc0',
    '#595388',
    '#605382',
    '#fff0d6',
    7,
  ) +
  repeat(32, (i) =>
    tree(
      i * 21 + 8,
      236,
      0.36 + rand() * 0.63,
      i % 2 ? '#8f82bd' : '#a493cd',
      '#b2a1d6',
    ),
  ) +
  rect(0, 238, 620, 72, 'url(#water)') +
  repeat(80, () =>
    rect(
      Math.round(rand() * 620),
      247 + Math.round(rand() * 62),
      5 + rand() * 50,
      rand() * 2 + 0.4,
      rand() < 0.6 ? '#fce5e6' : '#9694d2',
      1,
    ),
  ) +
  bridge +
  path('M620 236L407 294L430 310H620Z', '#8676b1') +
  path('M620 231L398 289L384 299L620 256Z', '#b39bcc') +
  repeat(10, (i) =>
    tree(
      448 + 20 * i,
      277 - i * 3,
      0.86 + i * 0.13,
      i % 2 ? '#685899' : '#836aaa',
      '#ae83ad',
    ),
  ) +
  tree(574, 240, 2.4, '#574983', '#966997') +
  tree(620, 248, 3.8, '#685295', '#926aaa') +
  path('M477 310L620 252V310Z', '#625283') +
  g(
    309,
    278,
    1,
    rect(-33, -6, 57, 6, '#fcf3df') +
      rect(-23, -10, 30, 4, '#f2dfd7') +
      path('M-45 0H44L34 7H-36Z', '#544879') +
      repeat(9, (i) => rect(i * 6 - 31, -5, 4, 3, '#9b93c4')) +
      rect(5, -16, 1, 7, '#644e88') +
      rect(6, -16, 7, 4, '#f3756a'),
  ) +
  repeat(5, (i) =>
    g(
      [241, 274, 290, 478, 493][i],
      [83, 60, 76, 45, 61][i],
      i % 2 ? 0.7 : 1,
      path('M-7 -2Q-2 -2 0 2Q2 -3 8 -4', 'none', '#655582', 1.65),
    ),
  ) +
  rect(0, 0, 620, 310, 'url(#fade)') +
  '</svg>'
writeFileSync('public/paris.svg', panorama.replace(/(\d+\.\d{2})\d+/g, '$1'))

import { describe, it, expect } from 'vitest'
import { clock, day, minutes, duration, distance, cost } from './format'
describe('Affichage du parcours', () => {
  it('préserve les heures civiles de Paris et ne se fie pas au fuseau de la machine', () => {
    expect(day('2027-02-06')).toBe('Samedi 6 février 2027')
    expect(clock('2027-02-06T11:00:00+01:00')).toBe('11:00')
    expect(
      minutes('2027-02-06T09:00:00+01:00', '2027-02-06T10:04:00+01:00'),
    ).toBe(64)
  })
  it('distingue la marche, le temps libre et les coûts faibles', () => {
    expect(distance(1998.2)).toBe('2 km')
    expect(duration(64)).toBe('1 h 04')
    expect(cost(0.0000809)).toContain('0000809')
  })
})

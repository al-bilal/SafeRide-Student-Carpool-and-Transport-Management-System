import { describe, expect, it } from 'vitest'

import { dayLabel, money, plural, timeLabel } from '../lib/format'

describe('formatting', () => {
  it('formats rupee strings without doing arithmetic on them', () => {
    expect(money('1200.00')).toBe('Rs. 1,200')
    expect(money('333.33')).toBe('Rs. 333.33')
    expect(money('14.30')).toBe('Rs. 14.30')
    expect(money(undefined)).toBe('-')
  })

  it('names nearby days relative to today', () => {
    const today = new Date(2030, 4, 20)
    expect(dayLabel('2030-05-20', today)).toBe('Today')
    expect(dayLabel('2030-05-21', today)).toBe('Tomorrow')
    expect(dayLabel('2030-05-19', today)).toBe('Yesterday')
    expect(dayLabel('2030-05-24', today)).toBe('Fri 24 May')
  })

  it('formats times and plurals', () => {
    expect(timeLabel('00:05')).toBe('12:05 am')
    expect(timeLabel('16:30')).toBe('4:30 pm')
    expect(plural(1, 'seat')).toBe('1 seat')
    expect(plural(3, 'seat')).toBe('3 seats')
  })
})

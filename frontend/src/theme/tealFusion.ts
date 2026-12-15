/**
 * VentureVerse — Teal Fusion Centralized Design System Tokens
 * Palette: Deep Emerald Teal, Ocean Teal, Primary Turquoise, Electric Aqua,
 * Soft Mint, Pale Mint Background, Pure White, and Graphite Typography.
 */

export const TEAL_FUSION = {
  primaryDarkTeal: '#073B3A',
  secondaryDarkTeal: '#0B5552',
  oceanTeal: '#087F80',
  primaryTeal: '#12B8AE',
  electricAqua: '#39E6D0',
  softMint: '#DDF8F2',
  paleBackground: '#F3FAF8',
  pureWhite: '#FFFFFF',
  graphiteText: '#172C2B',
  mutedText: '#6F8582',
  border: '#C9E4DE',
  glassSurface: 'rgba(255, 255, 255, 0.88)',
  darkGlassSurface: 'rgba(7, 59, 58, 0.90)',
  critical: '#D9435F',
} as const;

export const TEAL_CHART_SERIES = [
  TEAL_FUSION.oceanTeal,
  TEAL_FUSION.primaryTeal,
  TEAL_FUSION.electricAqua,
  TEAL_FUSION.secondaryDarkTeal,
  TEAL_FUSION.primaryDarkTeal,
] as const;

export const TEAL_3D_ACCENTS = {
  glassTint: 0x39e6d0,
  turquoiseHighlight: 0x12b8ae,
  oceanAccent: 0x087f80,
  deepEmerald: 0x073b3a,
  secondaryEmerald: 0x0b5552,
  electricAqua: 0x39e6d0,
  softMint: 0xddf8f2,
} as const;

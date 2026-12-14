import type { ChallengeMode, EnvironmentCode } from '../../api/game';

export interface EnvironmentThemeConfig {
  code: EnvironmentCode;
  name: string;
  subtitle: string;
  unlockLevel: number;
  difficultyMultiplier: number;
  skyColor: string;
  fogColor: string;
  roadColor: string;
  laneLineColor: string;
  curbEmissive: string;
  buildingCoolLight: string;
  buildingWarmLight: string;
  propType: 'trees' | 'pillars' | 'servers' | 'awnings' | 'monuments' | 'lamps';
}

export const RUSH_ENVIRONMENTS: Record<EnvironmentCode, EnvironmentThemeConfig> = {
  startup_city: {
    code: 'startup_city',
    name: 'Startup City',
    subtitle: 'Neon innovation boulevard with glass towers & trees',
    unlockLevel: 1,
    difficultyMultiplier: 1.0,
    skyColor: '#070d1f',
    fogColor: '#070d1f',
    roadColor: '#0f172a',
    laneLineColor: '#37d6c0',
    curbEmissive: '#8b7cff',
    buildingCoolLight: '#37d6c0',
    buildingWarmLight: '#fde68a',
    propType: 'trees',
  },
  retail_restaurant: {
    code: 'retail_restaurant',
    name: 'Retail & Restaurant District',
    subtitle: 'Warm commercial high-street with storefronts & awnings',
    unlockLevel: 1,
    difficultyMultiplier: 1.05,
    skyColor: '#170f1d',
    fogColor: '#170f1d',
    roadColor: '#1e1b29',
    laneLineColor: '#f6b94b',
    curbEmissive: '#fb923c',
    buildingCoolLight: '#fb923c',
    buildingWarmLight: '#fef08a',
    propType: 'awnings',
  },
  technology_park: {
    code: 'technology_park',
    name: 'Technology Park',
    subtitle: 'Cyber-blue R&D campus with data towers & server monoliths',
    unlockLevel: 2,
    difficultyMultiplier: 1.15,
    skyColor: '#051226',
    fogColor: '#051226',
    roadColor: '#0c1b33',
    laneLineColor: '#38bdf8',
    curbEmissive: '#06b6d4',
    buildingCoolLight: '#38bdf8',
    buildingWarmLight: '#a5f3fc',
    propType: 'servers',
  },
  financial_district: {
    code: 'financial_district',
    name: 'Financial District',
    subtitle: 'Emerald marble bank towers & high-stakes runway avenues',
    unlockLevel: 2,
    difficultyMultiplier: 1.2,
    skyColor: '#061714',
    fogColor: '#061714',
    roadColor: '#0d211d',
    laneLineColor: '#39d9a5',
    curbEmissive: '#10b981',
    buildingCoolLight: '#34d399',
    buildingWarmLight: '#fde68a',
    propType: 'pillars',
  },
  investor_district: {
    code: 'investor_district',
    name: 'Investor District',
    subtitle: 'Gold-accented venture capital boulevard & landmark towers',
    unlockLevel: 3,
    difficultyMultiplier: 1.28,
    skyColor: '#171207',
    fogColor: '#171207',
    roadColor: '#211b10',
    laneLineColor: '#f6c453',
    curbEmissive: '#eab308',
    buildingCoolLight: '#f6c453',
    buildingWarmLight: '#fef3c7',
    propType: 'monuments',
  },
  corporate_district: {
    code: 'corporate_district',
    name: 'Corporate District',
    subtitle: 'High-speed executive canyon with strict compliance gates',
    unlockLevel: 4,
    difficultyMultiplier: 1.38,
    skyColor: '#190916',
    fogColor: '#190916',
    roadColor: '#1f1021',
    laneLineColor: '#ff647c',
    curbEmissive: '#e11d48',
    buildingCoolLight: '#a78bfa',
    buildingWarmLight: '#fda4af',
    propType: 'lamps',
  },
};

export interface ChallengeModeConfig {
  mode: ChallengeMode;
  name: string;
  tagline: string;
  durationSec: number;
  lives: number;
  customerTarget: number;
  fundingTargetInr: number;
  speedBonus: number;
  defaultEnvironment: EnvironmentCode;
  obstacleBias: 'balanced' | 'burn' | 'compliance' | 'competitor';
  collectibleBias: 'balanced' | 'customer' | 'investor';
}

export const CHALLENGE_MODES: Record<ChallengeMode, ChallengeModeConfig> = {
  startup_rush: {
    mode: 'startup_rush',
    name: 'Startup Rush',
    tagline: 'Classic 60s endless runner balancing growth, funding & risk',
    durationSec: 60,
    lives: 3,
    customerTarget: 10,
    fundingTargetInr: 75000,
    speedBonus: 0,
    defaultEnvironment: 'startup_city',
    obstacleBias: 'balanced',
    collectibleBias: 'balanced',
  },
  customer_acquisition: {
    mode: 'customer_acquisition',
    name: 'Customer Acquisition Sprint',
    tagline: 'Acquire 16 customers fast while dodging rival blockers',
    durationSec: 55,
    lives: 3,
    customerTarget: 16,
    fundingTargetInr: 60000,
    speedBonus: 1.5,
    defaultEnvironment: 'retail_restaurant',
    obstacleBias: 'competitor',
    collectibleBias: 'customer',
  },
  investor_funding: {
    mode: 'investor_funding',
    name: 'Investor Funding Pitch Run',
    tagline: 'Capture high-value Investor Gems to raise ₹1,25,000+',
    durationSec: 55,
    lives: 3,
    customerTarget: 6,
    fundingTargetInr: 125000,
    speedBonus: 2.0,
    defaultEnvironment: 'investor_district',
    obstacleBias: 'burn',
    collectibleBias: 'investor',
  },
  cashflow_survival: {
    mode: 'cashflow_survival',
    name: 'Cashflow Survival',
    tagline: '2 lives only — jump over dense Cash-Burn Hurdles to survive',
    durationSec: 50,
    lives: 2,
    customerTarget: 8,
    fundingTargetInr: 50000,
    speedBonus: 2.2,
    defaultEnvironment: 'financial_district',
    obstacleBias: 'burn',
    collectibleBias: 'balanced',
  },
  compliance_run: {
    mode: 'compliance_run',
    name: 'Compliance Gauntlet',
    tagline: 'Master sliding under dense overhead Regulatory Compliance Gates',
    durationSec: 50,
    lives: 3,
    customerTarget: 8,
    fundingTargetInr: 50000,
    speedBonus: 2.5,
    defaultEnvironment: 'corporate_district',
    obstacleBias: 'compliance',
    collectibleBias: 'balanced',
  },
  competitor_avoidance: {
    mode: 'competitor_avoidance',
    name: 'Competitor Pivot Challenge',
    tagline: 'Rapid lane switching past aggressive Competitor Walls',
    durationSec: 50,
    lives: 3,
    customerTarget: 10,
    fundingTargetInr: 60000,
    speedBonus: 3.0,
    defaultEnvironment: 'technology_park',
    obstacleBias: 'competitor',
    collectibleBias: 'customer',
  },
  business_crisis: {
    mode: 'business_crisis',
    name: 'Timed Business Crisis',
    tagline: 'High-speed 45s crisis survival with frequent market shocks',
    durationSec: 45,
    lives: 2,
    customerTarget: 8,
    fundingTargetInr: 75000,
    speedBonus: 3.8,
    defaultEnvironment: 'corporate_district',
    obstacleBias: 'balanced',
    collectibleBias: 'balanced',
  },
  final_founder: {
    mode: 'final_founder',
    name: 'Final Founder Challenge',
    tagline: 'Ultimate 75s executive gauntlet — all events, max speed, top XP',
    durationSec: 75,
    lives: 3,
    customerTarget: 18,
    fundingTargetInr: 150000,
    speedBonus: 3.5,
    defaultEnvironment: 'investor_district',
    obstacleBias: 'balanced',
    collectibleBias: 'investor',
  },
};

export interface RandomBusinessEvent {
  code: string;
  title: string;
  description: string;
  tone: 'positive' | 'warning' | 'critical';
  speedDelta: number;
  bonusMultiplier: number;
}

export const RANDOM_BUSINESS_EVENTS: RandomBusinessEvent[] = [
  {
    code: 'demand_surge',
    title: 'Customer Demand Surge!',
    description: 'Viral word-of-mouth! Extra Customer Orbs ahead (+1x bonus).',
    tone: 'positive',
    speedDelta: 1.0,
    bonusMultiplier: 1,
  },
  {
    code: 'investor_pitch_window',
    title: 'Investor Pitch Window!',
    description: 'Angels are watching — grab golden Investor Gems!',
    tone: 'positive',
    speedDelta: 0.5,
    bonusMultiplier: 1,
  },
  {
    code: 'viral_marketing',
    title: 'Marketing Campaign Went Viral!',
    description: 'Double acquisition momentum for the next 8 seconds!',
    tone: 'positive',
    speedDelta: 1.5,
    bonusMultiplier: 1,
  },
  {
    code: 'unexpected_cost',
    title: 'Unexpected Operating Cost!',
    description: 'Watch out for sudden Cash-Burn Hurdles — Jump (W/Space)!',
    tone: 'critical',
    speedDelta: 1.2,
    bonusMultiplier: 0,
  },
  {
    code: 'competitor_price_war',
    title: 'Competitor Price War!',
    description: 'Rivals blocking lanes — switch lanes rapidly to pivot!',
    tone: 'warning',
    speedDelta: 2.0,
    bonusMultiplier: 0,
  },
  {
    code: 'supply_shortage',
    title: 'Supply Chain Bottleneck!',
    description: 'Tighter lanes ahead — stay sharp and protect runway lives!',
    tone: 'warning',
    speedDelta: 1.6,
    bonusMultiplier: 0,
  },
  {
    code: 'compliance_audit',
    title: 'Regulatory Compliance Audit!',
    description: 'Overhead Compliance Gates incoming — Slide (S/Down)!',
    tone: 'critical',
    speedDelta: 1.2,
    bonusMultiplier: 0,
  },
];

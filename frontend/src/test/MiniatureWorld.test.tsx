import { render, screen, fireEvent } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { AccessibilityProvider } from '../context/AccessibilityContext';
import { MiniatureHQNightScene } from '../components/three/environments/MiniatureHQNightScene';
import { MiniatureBoardroomScene } from '../components/three/environments/MiniatureBoardroomScene';
import { MiniatureDepartmentScene } from '../components/three/environments/MiniatureDepartmentScene';
import { TEN_CAMPUS_BUILDINGS } from '../components/three/environments/MiniatureCampusScene';
import { CHARACTER_ASSET_MANIFEST } from '../components/three/characters/CharacterSystem';

describe('Realistic 3D Miniature Business World Engine', () => {
  it('defines all 10 recognizable architectural miniature campus buildings', () => {
    expect(TEN_CAMPUS_BUILDINGS).toHaveLength(10);
    const ids = TEN_CAMPUS_BUILDINGS.map((b) => b.id);
    expect(ids).toEqual(
      expect.arrayContaining([
        'hq',
        'finance',
        'marketing',
        'operations',
        'hr',
        'technology',
        'boardroom',
        'strategy',
        'analytics',
        'workspace',
      ]),
    );
  });

  it('declares honest GLB drop-in asset manifest for all executive roles', () => {
    expect(CHARACTER_ASSET_MANIFEST.founder.glbUrl).toBe('/models/characters/founder.glb');
    expect(CHARACTER_ASSET_MANIFEST.cfo.requiredClips).toContain('Talk');
    expect(CHARACTER_ASSET_MANIFEST.cmo.requiredClips).toContain('Present');
  });

  it('renders MiniatureHQNightScene accessible fallback cleanly without WebGL crashes', () => {
    render(
      <AccessibilityProvider>
        <MiniatureHQNightScene mode="login" height={320} />
      </AccessibilityProvider>,
    );
    expect(screen.getByText(/VentureVerse Startup Headquarters/i)).toBeInTheDocument();
  });

  it('renders MiniatureBoardroomScene and allows switching active executive speaker', () => {
    const onSelect = vi.fn();
    render(
      <AccessibilityProvider>
        <MiniatureBoardroomScene
          headline="Cash Runway Alert"
          metrics={['Cash: ₹1,20,000', 'Severity: High']}
          activeSpeakerRole="cfo"
          onSelectExecutive={onSelect}
        />
      </AccessibilityProvider>,
    );
    expect(screen.getByText(/Miniature Executive Boardroom/i)).toBeInTheDocument();
    expect(screen.getByText(/Architectural Miniature Stand-Ins · GLB Rig Ready/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'CMO' }));
    expect(onSelect).toHaveBeenCalledWith('cmo');
  });

  it('renders industry-aware MiniatureDepartmentScene fallback with real metrics', () => {
    render(
      <AccessibilityProvider>
        <MiniatureDepartmentScene
          department="operations"
          industryCode="saas"
          title="Cloud Operations Center"
          metrics={['Uptime: 99.9%', 'Active Tenants: 420']}
        />
      </AccessibilityProvider>,
    );
    expect(screen.getAllByText(/Cloud Operations Center/i).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText(/Uptime: 99.9%/i)).toBeInTheDocument();
  });
});

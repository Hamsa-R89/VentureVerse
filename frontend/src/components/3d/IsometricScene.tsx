import {
  MiniatureCampusScene,
  TEN_CAMPUS_BUILDINGS,
  type CampusBuilding,
} from '../three/environments/MiniatureCampusScene';

export type SceneBuilding = CampusBuilding;

export const DEFAULT_STARTUP_BUILDINGS: SceneBuilding[] = TEN_CAMPUS_BUILDINGS.slice(0, 6);

export function IsometricScene({
  buildings = DEFAULT_STARTUP_BUILDINGS,
  height = 380,
  title = 'Interactive Miniature Startup Campus',
  onSelectBuilding,
  compact = false,
  industryCode = 'foodtech',
  hqTier = 1,
  dayMode = false,
}: {
  buildings?: SceneBuilding[];
  height?: number;
  title?: string;
  onSelectBuilding?: (building: SceneBuilding) => void;
  compact?: boolean;
  industryCode?: string;
  hqTier?: number;
  dayMode?: boolean;
}) {
  return (
    <MiniatureCampusScene
      buildings={buildings}
      height={height}
      title={title}
      onSelectBuilding={onSelectBuilding}
      compact={compact}
      industryCode={industryCode}
      hqTier={hqTier}
      dayMode={dayMode}
    />
  );
}

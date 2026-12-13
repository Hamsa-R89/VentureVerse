import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export type CharacterRole =
  | 'founder'
  | 'ceo'
  | 'cfo'
  | 'cmo'
  | 'coo'
  | 'hr'
  | 'cto'
  | 'employee';

export type CharacterAction =
  | 'Idle'
  | 'Walk'
  | 'Sit'
  | 'Stand'
  | 'Talk'
  | 'Listen'
  | 'Type'
  | 'Point'
  | 'Present'
  | 'Gesture'
  | 'React';

export interface CharacterAssetSpec {
  role: CharacterRole;
  displayName: string;
  suitColor: string;
  accentColor: string;
  skinTone: string;
  hairColor: string;
  /**
   * Drop-in path for licensed rigged .glb human avatar models (CC0 / MIT / commercial license).
   * When present in frontend/public/models/characters/, GLTFLoader + THREE.AnimationMixer
   * automatically load and animate the rigged human model.
   */
  glbUrl: string;
  requiredClips: CharacterAction[];
}

export const CHARACTER_ASSET_MANIFEST: Record<CharacterRole, CharacterAssetSpec> = {
  founder: {
    role: 'founder',
    displayName: 'Founder / CEO',
    suitColor: '#1e293b',
    accentColor: '#10b981',
    skinTone: '#d9a074',
    hairColor: '#1e1b18',
    glbUrl: '/models/characters/founder.glb',
    requiredClips: ['Idle', 'Walk', 'Sit', 'Stand', 'Talk', 'Listen', 'Present'],
  },
  ceo: {
    role: 'ceo',
    displayName: 'Chief Executive',
    suitColor: '#172554',
    accentColor: '#37d6c0',
    skinTone: '#e2b48d',
    hairColor: '#27201c',
    glbUrl: '/models/characters/ceo.glb',
    requiredClips: ['Idle', 'Sit', 'Stand', 'Talk', 'Listen', 'Present'],
  },
  cfo: {
    role: 'cfo',
    displayName: 'CFO · Finance',
    suitColor: '#1e293b',
    accentColor: '#39d9a5',
    skinTone: '#c68c60',
    hairColor: '#1c1917',
    glbUrl: '/models/characters/cfo.glb',
    requiredClips: ['Idle', 'Sit', 'Talk', 'Listen', 'Point', 'Type'],
  },
  cmo: {
    role: 'cmo',
    displayName: 'CMO · Marketing',
    suitColor: '#312e81',
    accentColor: '#37d6c0',
    skinTone: '#e6b89c',
    hairColor: '#3b2416',
    glbUrl: '/models/characters/cmo.glb',
    requiredClips: ['Idle', 'Sit', 'Talk', 'Listen', 'Gesture', 'Present'],
  },
  coo: {
    role: 'coo',
    displayName: 'COO · Operations',
    suitColor: '#334155',
    accentColor: '#f6b94b',
    skinTone: '#b97e56',
    hairColor: '#18181b',
    glbUrl: '/models/characters/coo.glb',
    requiredClips: ['Idle', 'Sit', 'Talk', 'Listen', 'Point', 'React'],
  },
  hr: {
    role: 'hr',
    displayName: 'HR Director',
    suitColor: '#3f2e4d',
    accentColor: '#f472b6',
    skinTone: '#d49a6a',
    hairColor: '#291a12',
    glbUrl: '/models/characters/hr.glb',
    requiredClips: ['Idle', 'Sit', 'Talk', 'Listen', 'Gesture'],
  },
  cto: {
    role: 'cto',
    displayName: 'CTO · Technology',
    suitColor: '#0f172a',
    accentColor: '#a78bfa',
    skinTone: '#e0b08a',
    hairColor: '#27272a',
    glbUrl: '/models/characters/cto.glb',
    requiredClips: ['Idle', 'Sit', 'Talk', 'Listen', 'Type', 'Point'],
  },
  employee: {
    role: 'employee',
    displayName: 'Team Specialist',
    suitColor: '#1e293b',
    accentColor: '#60a5fa',
    skinTone: '#d69f74',
    hairColor: '#221c18',
    glbUrl: '/models/characters/employee.glb',
    requiredClips: ['Idle', 'Sit', 'Type', 'Walk', 'Talk'],
  },
};

export interface MiniatureCharacterHandle {
  group: THREE.Group;
  role: CharacterRole;
  /**
   * True when using the articulated architectural miniature stand-in because
   * licensed rigged .glb human assets are not yet present in public/models/characters/.
   */
  isProceduralStandIn: boolean;
  setAction: (action: CharacterAction) => void;
  setHighlighted: (highlighted: boolean) => void;
  update: (elapsedSeconds: number, deltaSeconds: number) => void;
}

/**
 * Builds an articulated architectural scale-model business figure (clearly labeled as
 * a miniature stand-in when rigged .glb human models are not yet bundled).
 */
export function createArticulatedMiniatureFigure(
  role: CharacterRole,
  options?: { seated?: boolean; scale?: number },
): MiniatureCharacterHandle {
  const spec = CHARACTER_ASSET_MANIFEST[role];
  const seated = options?.seated ?? false;
  const scale = options?.scale ?? 1;

  const root = new THREE.Group();
  root.scale.setScalar(scale);

  const suitMat = new THREE.MeshStandardMaterial({
    color: spec.suitColor,
    roughness: 0.55,
    metalness: 0.12,
  });
  const shirtMat = new THREE.MeshStandardMaterial({
    color: '#e2e8f0',
    roughness: 0.65,
  });
  const tieMat = new THREE.MeshStandardMaterial({
    color: spec.accentColor,
    emissive: spec.accentColor,
    emissiveIntensity: 0.18,
    roughness: 0.4,
  });
  const skinMat = new THREE.MeshStandardMaterial({
    color: spec.skinTone,
    roughness: 0.65,
  });
  const hairMat = new THREE.MeshStandardMaterial({
    color: spec.hairColor,
    roughness: 0.75,
  });
  const darkShoeMat = new THREE.MeshStandardMaterial({
    color: '#090d16',
    roughness: 0.5,
  });

  // Legs
  const leftLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.48, 10), suitMat);
  const rightLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.055, 0.48, 10), suitMat);
  if (seated) {
    leftLeg.rotation.x = Math.PI / 2.2;
    rightLeg.rotation.x = Math.PI / 2.2;
    leftLeg.position.set(-0.085, 0.34, 0.18);
    rightLeg.position.set(0.085, 0.34, 0.18);
  } else {
    leftLeg.position.set(-0.085, 0.25, 0);
    rightLeg.position.set(0.085, 0.25, 0);
  }
  leftLeg.castShadow = true;
  rightLeg.castShadow = true;
  root.add(leftLeg, rightLeg);

  if (!seated) {
    const shoeL = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.06, 0.18), darkShoeMat);
    shoeL.position.set(-0.085, 0.03, 0.03);
    const shoeR = shoeL.clone();
    shoeR.position.x = 0.085;
    root.add(shoeL, shoeR);
  }

  // Upper body pivot (for breathing, leaning, talking)
  const upperBody = new THREE.Group();
  upperBody.position.y = seated ? 0.38 : 0.49;
  root.add(upperBody);

  // Tailored torso
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.135, 0.44, 12), suitMat);
  torso.position.y = 0.22;
  torso.castShadow = true;
  upperBody.add(torso);

  // Shirt V-front + accent tie/scarf
  const shirt = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.22, 0.04), shirtMat);
  shirt.position.set(0, 0.31, 0.13);
  upperBody.add(shirt);

  const tie = new THREE.Mesh(new THREE.BoxGeometry(0.038, 0.18, 0.045), tieMat);
  tie.position.set(0, 0.29, 0.138);
  upperBody.add(tie);

  // Neck & Head group
  const headGroup = new THREE.Group();
  headGroup.position.set(0, 0.5, 0);
  upperBody.add(headGroup);

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.055, 0.08, 10), skinMat);
  neck.position.y = -0.02;
  headGroup.add(neck);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.125, 16, 14), skinMat);
  head.position.y = 0.09;
  head.castShadow = true;
  headGroup.add(head);

  const hair = new THREE.Mesh(
    new THREE.SphereGeometry(0.13, 14, 10, 0, Math.PI * 2, 0, Math.PI * 0.58),
    hairMat,
  );
  hair.position.set(0, 0.105, -0.01);
  headGroup.add(hair);

  // Articulated arms
  const leftArmPivot = new THREE.Group();
  leftArmPivot.position.set(-0.2, 0.4, 0);
  const leftArm = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.04, 0.36, 10), suitMat);
  leftArm.position.y = -0.17;
  leftArm.castShadow = true;
  const leftHand = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 10), skinMat);
  leftHand.position.y = -0.36;
  leftArmPivot.add(leftArm, leftHand);
  upperBody.add(leftArmPivot);

  const rightArmPivot = new THREE.Group();
  rightArmPivot.position.set(0.2, 0.4, 0);
  const rightArm = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.04, 0.36, 10), suitMat);
  rightArm.position.y = -0.17;
  rightArm.castShadow = true;
  const rightHand = new THREE.Mesh(new THREE.SphereGeometry(0.042, 10, 10), skinMat);
  rightHand.position.y = -0.36;
  rightArmPivot.add(rightArm, rightHand);
  upperBody.add(rightArmPivot);

  // Subtle active-speaker halo ring on floor/chair base
  const haloMat = new THREE.MeshBasicMaterial({
    color: spec.accentColor,
    transparent: true,
    opacity: 0,
    side: THREE.DoubleSide,
  });
  const halo = new THREE.Mesh(new THREE.RingGeometry(0.28, 0.36, 28), haloMat);
  halo.rotation.x = -Math.PI / 2;
  halo.position.y = 0.02;
  root.add(halo);

  let currentAction: CharacterAction = seated ? 'Sit' : 'Idle';
  let isHighlighted = false;

  return {
    group: root,
    role,
    isProceduralStandIn: true,
    setAction(action: CharacterAction) {
      currentAction = action;
    },
    setHighlighted(highlighted: boolean) {
      isHighlighted = highlighted;
      haloMat.opacity = highlighted ? 0.85 : 0;
    },
    update(elapsed: number, _delta: number) {
      const phase = elapsed + role.length * 0.7;

      // Subtle breathing
      upperBody.position.y = (seated ? 0.38 : 0.49) + Math.sin(phase * 2.0) * 0.006;

      if (currentAction === 'Talk' || currentAction === 'Present' || currentAction === 'Gesture') {
        headGroup.rotation.y = Math.sin(phase * 2.4) * 0.16;
        headGroup.rotation.x = Math.sin(phase * 3.1) * 0.07;
        rightArmPivot.rotation.x = -0.75 + Math.sin(phase * 4.0) * 0.25;
        rightArmPivot.rotation.z = -0.22 - Math.abs(Math.sin(phase * 2.0)) * 0.12;
        leftArmPivot.rotation.x = -0.45 + Math.cos(phase * 3.4) * 0.18;
        leftArmPivot.rotation.z = 0.14;
        upperBody.rotation.x = 0.06;
      } else if (currentAction === 'Type') {
        headGroup.rotation.x = 0.18;
        headGroup.rotation.y = Math.sin(phase * 0.9) * 0.08;
        leftArmPivot.rotation.x = -0.95 + Math.sin(phase * 9.0) * 0.06;
        rightArmPivot.rotation.x = -0.95 + Math.cos(phase * 9.5) * 0.06;
        leftArmPivot.rotation.z = -0.1;
        rightArmPivot.rotation.z = 0.1;
        upperBody.rotation.x = 0.08;
      } else if (currentAction === 'Walk') {
        leftLeg.rotation.x = Math.sin(phase * 5.0) * 0.35;
        rightLeg.rotation.x = -Math.sin(phase * 5.0) * 0.35;
        leftArmPivot.rotation.x = -Math.sin(phase * 5.0) * 0.3;
        rightArmPivot.rotation.x = Math.sin(phase * 5.0) * 0.3;
        headGroup.rotation.y = Math.sin(phase * 1.4) * 0.08;
      } else {
        // Idle / Sit / Listen
        headGroup.rotation.y = Math.sin(phase * 0.8) * 0.1;
        headGroup.rotation.x = Math.sin(phase * 1.3) * 0.04;
        leftArmPivot.rotation.x = seated ? -0.45 : 0;
        rightArmPivot.rotation.x = seated ? -0.45 : 0;
        leftArmPivot.rotation.z = 0.08;
        rightArmPivot.rotation.z = -0.08;
        upperBody.rotation.x = 0;
      }

      if (isHighlighted) {
        halo.scale.setScalar(1 + Math.sin(elapsed * 4.0) * 0.08);
      }
    },
  };
}

/**
 * Clean GLTFLoader + THREE.AnimationMixer integration hook for licensed rigged .glb
 * human avatars. When a valid .glb exists at `spec.glbUrl`, it loads the skeletal mesh
 * and binds named animation clips; otherwise it gracefully resolves to `null` so the
 * caller keeps the articulated architectural miniature stand-in without throwing errors.
 */
export async function tryLoadRiggedGlbCharacter(
  role: CharacterRole,
): Promise<{ scene: THREE.Group; mixer: THREE.AnimationMixer; clips: THREE.AnimationClip[] } | null> {
  const spec = CHARACTER_ASSET_MANIFEST[role];
  if (typeof window === 'undefined' || typeof fetch === 'undefined') return null;

  try {
    const headRes = await fetch(spec.glbUrl, { method: 'HEAD' });
    if (!headRes.ok) return null;
    const loader = new GLTFLoader();
    const gltf = await loader.loadAsync(spec.glbUrl);
    const mixer = new THREE.AnimationMixer(gltf.scene);
    return {
      scene: gltf.scene,
      mixer,
      clips: gltf.animations,
    };
  } catch {
    return null;
  }
}

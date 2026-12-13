import React, { createContext, useContext, useEffect, useState } from 'react';

interface AccessibilityContextValue {
  reducedMotion: boolean;
  disable3D: boolean;
  toggleReducedMotion: () => void;
  toggleDisable3D: () => void;
}

const AccessibilityContext = createContext<AccessibilityContextValue | null>(null);

const REDUCED_MOTION_KEY = 'vv_reduced_motion';
const DISABLE_3D_KEY = 'vv_disable_3d';

export function AccessibilityProvider({ children }: { children: React.ReactNode }) {
  const [reducedMotion, setReducedMotion] = useState<boolean>(() => {
    const saved = localStorage.getItem(REDUCED_MOTION_KEY);
    if (saved !== null) return saved === 'true';
    if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
      return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    }
    return false;
  });

  const [disable3D, setDisable3D] = useState<boolean>(() => {
    return localStorage.getItem(DISABLE_3D_KEY) === 'true';
  });

  useEffect(() => {
    localStorage.setItem(REDUCED_MOTION_KEY, String(reducedMotion));
  }, [reducedMotion]);

  useEffect(() => {
    localStorage.setItem(DISABLE_3D_KEY, String(disable3D));
  }, [disable3D]);

  return (
    <AccessibilityContext.Provider
      value={{
        reducedMotion,
        disable3D,
        toggleReducedMotion: () => setReducedMotion((v) => !v),
        toggleDisable3D: () => setDisable3D((v) => !v),
      }}
    >
      {children}
    </AccessibilityContext.Provider>
  );
}

export function useAccessibility(): AccessibilityContextValue {
  const ctx = useContext(AccessibilityContext);
  if (!ctx) {
    return {
      reducedMotion: false,
      disable3D: false,
      toggleReducedMotion: () => {},
      toggleDisable3D: () => {},
    };
  }
  return ctx;
}

import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import * as THREE from 'three';
import { AppErrorBoundary } from '../App';
import { apiRequest, ApiError } from '../api/client';
import { disposeThreeResources } from '../components/three/core/sceneUtils';

describe('Frontend Reliability & Anti-Freeze Guards', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('catches render exceptions in AppErrorBoundary and provides recovery controls', () => {
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});
    let shouldThrow = true;
    function UnstableWidget() {
      if (shouldThrow) {
        throw new Error('Simulated WebGL context failure');
      }
      return <div>Recovered Workspace</div>;
    }

    render(
      <AppErrorBoundary>
        <UnstableWidget />
      </AppErrorBoundary>,
    );

    expect(screen.getByText('Workspace Recovery')).toBeInTheDocument();
    expect(screen.getByText(/Simulated WebGL context failure/i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Return to Dashboard/i })).toHaveAttribute('href', '/dashboard');

    shouldThrow = false;
    fireEvent.click(screen.getByRole('button', { name: /Retry Screen/i }));
    expect(screen.getByText('Recovered Workspace')).toBeInTheDocument();
    consoleSpy.mockRestore();
  });

  it('aborts hung API requests with 408 request_timeout instead of hanging forever', async () => {
    const abortErr = new DOMException('The operation was aborted.', 'AbortError');
    vi.spyOn(globalThis, 'fetch').mockImplementation(
      (_input, init) =>
        new Promise((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(abortErr));
        }),
    );

    let caught: unknown = null;
    try {
      await apiRequest('/health', { timeoutMs: 25, skipAuth: true });
    } catch (err) {
      caught = err;
    }

    expect(caught).toBeInstanceOf(ApiError);
    expect((caught as ApiError).status).toBe(408);
    expect((caught as ApiError).code).toBe('request_timeout');
  });

  it('releases WebGL context via forceContextLoss during Three.js resource disposal', () => {
    const scene = new THREE.Scene();
    const domElement = document.createElement('canvas');
    const parent = document.createElement('div');
    parent.appendChild(domElement);

    const mockRenderer = {
      dispose: vi.fn(),
      forceContextLoss: vi.fn(),
      domElement,
    } as unknown as THREE.WebGLRenderer;

    disposeThreeResources(scene, mockRenderer);

    expect(mockRenderer.dispose).toHaveBeenCalledTimes(1);
    expect(mockRenderer.forceContextLoss).toHaveBeenCalledTimes(1);
    expect(parent.contains(domElement)).toBe(false);
  });
});

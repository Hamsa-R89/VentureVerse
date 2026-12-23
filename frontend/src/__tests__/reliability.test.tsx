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

  it('surfaces specific field validation details on 422 and preserves backend 503 messages', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: 'validation_error',
            message: 'Request validation failed.',
            details: [
              {
                loc: ['body', 'password'],
                msg: 'Value error, Password must include at least one uppercase letter.',
              },
            ],
          },
        }),
        { status: 422, headers: { 'content-type': 'application/json' } },
      ),
    );

    await expect(
      apiRequest('/auth/register', { method: 'POST', body: {}, skipAuth: true }),
    ).rejects.toMatchObject({
      status: 422,
      code: 'validation_error',
      message: 'password: Password must include at least one uppercase letter.',
    });

    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: {
            code: 'database_error',
            message: 'A database error occurred while processing the request.',
          },
        }),
        { status: 503, headers: { 'content-type': 'application/json' } },
      ),
    );

    await expect(
      apiRequest('/auth/register', { method: 'POST', body: {}, skipAuth: true }),
    ).rejects.toMatchObject({
      status: 503,
      code: 'database_error',
      message: 'A database error occurred while processing the request.',
    });
  });
});

import assert from 'node:assert/strict';
import { after, test } from 'node:test';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const frontend = fileURLToPath(new URL('../../src/frontend/', import.meta.url));
const require = createRequire(`${frontend}package.json`);
const { createServer } = await import(require.resolve('vite'));
const React = require('react');
const { renderToStaticMarkup } = require('react-dom/server');
const server = await createServer({ root: frontend, server: { middlewareMode: true, hmr: false, ws: false, watch: null }, appType: 'custom' });
after(() => server.close());
const { default: VideoPreview, StatusBadge } = await server.ssrLoadModule('/src/VideoStatus.jsx');

test('failed jobs display a terminal error and retry instead of a spinner', () => {
  const badge = renderToStaticMarkup(React.createElement(StatusBadge, { status: 'failed' }));
  const preview = renderToStaticMarkup(React.createElement(VideoPreview, {
    video: { status: 'failed', status_message: 'Video üretilemedi.' }, onRetry() {},
  }));
  assert.match(badge, /Başarısız/);
  assert.match(preview, /Video üretilemedi/);
  assert.match(preview, /Yeniden dene/);
  assert.doesNotMatch(preview, /animate-spin|sahneleri hazırlıyor|<video/);
});

test('processing jobs show progress and completed jobs play their MP4', () => {
  const processing = renderToStaticMarkup(React.createElement(VideoPreview, { video: { status: 'processing' } }));
  assert.match(processing, /animate-spin/);
  assert.doesNotMatch(processing, /Yeniden dene/);
  const completed = renderToStaticMarkup(React.createElement(VideoPreview, {
    video: { status: 'completed', video_url: '/media/test.mp4' },
  }));
  assert.match(completed, /<video/);
  assert.match(completed, /src="\/media\/test.mp4"/);
  assert.doesNotMatch(completed, /animate-spin|Yeniden dene/);
});

const assert = require('node:assert/strict');
const fs = require('node:fs');
const test = require('node:test');
const vm = require('node:vm');

test('all-camera live view always requests the explicit low-latency sub stream', () => {
  const html = fs.readFileSync('live_all.html', 'utf8');
  assert.match(html, /const feedUrl = \(card\) => `\/cam\$\{card\.dataset\.cameraId\}\?stream=sub&view=live_preview&_=/);
  assert.match(html, /Luồng phụ · độ trễ thấp/);
  assert.doesNotMatch(html, /querySelector\('\.stream'\)|stream=auto|stream=main|\.value = 'main'/);
});

test('live video and MJPEG visibility follow the selected renderer, in both screens', () => {
  const html = fs.readFileSync('index.html', 'utf8');
  // These rules must outrank the shared .player video/.live-stream display:block
  // rule so live and replay cannot cover each other.
  assert.match(html, /\.player video\[hidden\], \.player \.live-stream\[hidden\]\s*\{\s*display:\s*none;\s*\}/);
  assert.doesNotMatch(html, /\.screen\.is-live \.player video\s*\{\s*display:\s*none/);
  assert.doesNotMatch(html, /\.screen\.is-live \.live-stream\s*\{\s*display:\s*block/);
  assert.match(html, /video\.srcObject=null;video\.hidden=true;\s*stream\.src=/);
  assert.match(html, /stream\.onload=\(\)=>\{[\s\S]*?stream\.hidden=false;/);
  assert.match(html, /if\(isLive\)\{disposeHevc\(video\);video\._hevcPending=false;video\._nativeAudio=false;video\.muted=true;/);
  assert.match(html, /stream\.onerror=\(\)=>\{\s*if\(!screenEl\.classList\.contains\("is-live"\)\|\|!stream\.getAttribute\("src"\)\)return;/);
  for (const id of ['videoPlayer', 'cutPlayer', 'liveStream', 'cutLiveStream']) {
    assert.ok(html.includes(`id="${id}"`), `missing renderer ${id}`);
  }
});

test('live preview uses MJPEG directly without WebRTC negotiation on every screen', () => {
  for (const path of ['index.html', 'live_all.html']) {
    const html = fs.readFileSync(path, 'utf8');
    assert.doesNotMatch(html, /RTCPeerConnection|\/api\/go2rtc\/webrtc|createOffer|setRemoteDescription/);
  }
  const html = fs.readFileSync('index.html', 'utf8');
  assert.match(html, /stream\.src=`\/cam\$\{CAMERA_ID\}\?stream=sub&view=live_preview&live=/);
  assert.match(html, /if\(loading\)loading\.hidden=false;\s*stream\.hidden=false;\s*stream\.onload=/);
  assert.doesNotMatch(html, /setTimeout\(\(\)=>\{if\(loading\)loading\.hidden=true/);
  const grid = fs.readFileSync('live_all.html', 'utf8');
  assert.match(grid, /function openCamera\(card\)[\s\S]*?startMjpeg\(card\);/);
});

test('grid open and close attach and release the MJPEG image without a peer connection', () => {
  const html = fs.readFileSync('live_all.html', 'utf8');
  const source = html.slice(html.indexOf('    const feedUrl ='), html.indexOf("    document.querySelectorAll('.camera').forEach"));
  const element = () => ({classList: {add() {}, remove() {}}, removeAttribute(key) { delete this[key]; }});
  const image = element(), video = element(), badge = element(), off = element(), toggle = element();
  const elements = {'.feed': image, '.feed-video': video, '.badge-live': badge, '.off': off, '.toggle': toggle};
  const card = {dataset: {cameraId: '2'}, querySelector: selector => elements[selector]};
  const context = vm.createContext({card});
  vm.runInContext(source, context);
  vm.runInContext('openCamera(card)', context);
  assert.equal(card.dataset.open, 'yes');
  assert.match(image.src, /^\/cam2\?stream=sub&view=live_preview&_=/);
  assert.equal(video.srcObject, null);
  vm.runInContext('closeCamera(card)', context);
  assert.equal(card.dataset.open, 'no');
  assert.equal(image.src, undefined);
  assert.equal(video.srcObject, null);
});

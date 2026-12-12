// Validate the exact browser SHA256 fallback extracted from the shipped UI.
const fs=require('node:fs'), crypto=require('node:crypto'), assert=require('node:assert/strict');
const html=fs.readFileSync('firmware/status-webhook/github_ota_ui.html','utf8');
const body=html.slice(html.indexOf('    function sha256Fallback('),html.indexOf('    function hashFile('));
const sha=new Function(body+'\nreturn sha256Fallback;')();
for (const n of [0,1,55,56,63,64,65,1024,1298144,1835008]){
  const buf=crypto.randomBytes(n);
  const bytes=buf.buffer.slice(buf.byteOffset,buf.byteOffset+buf.byteLength);
  assert.equal(sha(bytes),crypto.createHash('sha256').update(buf).digest('hex'),'length '+n);
}
console.log('Browser SHA256 fallback verified against Node crypto.');

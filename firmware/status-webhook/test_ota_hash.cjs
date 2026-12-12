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

// Test the exact shared progress renderer, including both DOM outputs.
const nodes={progress:{value:0},percent:{textContent:''}};
const renderProgress=new Function('$',html.slice(html.indexOf('    function setProgress('),html.indexOf('    // Local HTTP'))+'\nreturn setProgress;')(id=>nodes[id]);
for(const [input,want] of [[0,0],[67.9,67],[99,99],[100,100],[-1,0],[101,100],[NaN,0]]){
  renderProgress(input);
  assert.equal(nodes.progress.value,want);
  assert.equal(nodes.percent.textContent,want+' %');
}
assert.ok(html.includes('setProgress(Math.min(99,'));
assert.ok(html.includes("xhr.upload.onload=function(){setProgress(99);"));
assert.ok(html.includes("if(xhr.status===200){setProgress(100);"));
assert.ok(html.includes('setProgress(s.progress || 0)'));
assert.ok(html.includes('id="github_ota_percent"'));
console.log('Numeric OTA progress renderer verified.');

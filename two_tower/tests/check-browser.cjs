// Test the local scoring module against independent full-precision Python output.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const html = fs.readFileSync(process.argv[2], 'utf8');
const data = JSON.parse(html.split('const catalog=')[1].split(';</script>')[0]);
const reference = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const script = path.resolve(__dirname, '../assets/app.js');
assert(html.includes(fs.readFileSync(script, 'utf8')));
const {rankings} = require(script);
assert.equal(reference.length, 78);
for (const row of reference) {
  const orders = rankings(data, row.selection);
  for (const method of ['text', 'learned', 'reranked']) {
    assert.deepEqual(orders[method].slice(0,5), row[method], row.selection+' '+method);
  }
}
console.log('All 234 top-five rankings agree.');

'use strict';

const {test} = require('node:test');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const {compareJsonShape: compare} = require('./compare.cjs');
const cli = (...args) => spawnSync(process.execPath, ['compare.cjs',...args], {cwd:__dirname,encoding:'utf8'});

test('Тип SKU и отсутствие значений в отчёте', () => {
  const result = cli('sample.json', 'export.json');
  assert.equal(result.status,1);
  assert.deepEqual(JSON.parse(result.stdout), {differences:1,rows:[{path:'$.offerIds[0]',left:'строка',right:'число'}]});
  assert(!result.stdout.includes('00042'));
});

test('Другая строка того же типа не меняет структуру', () => {
  assert.equal(compare('{"Код":"00042"}','{"Код":"42"}').differences,0);
  assert.equal(cli('sample.json','sample.json').status,0);
});

test('Отсутствие, null и пустая строка', () => {
  const r = compare('{"a":null,"b":"","c":false}', '{"b":null,"c":false,"d":null}');
  assert.equal(r.differences,3);
  assert.deepEqual(r.rows.map(x=>x.right), ['нет поля','null','null']);
});

test('Дубли с экранированием, а также запятые внутри строки', () => {
  assert.throws(()=>compare('{"a":4,"\\u0061":2}','{}'),/повторяется/);
  assert.equal(compare('{"a":"\\\\:\\"","b":{"a":2}}','{"b":{"a":3},"a":",:"}').differences,0);
});

test('Нестандартные ключи и порядок свойств', () => {
  const r=compare('{"__proto__":null,"constructor":{},"a.b":[]}', '{"a.b":{},"constructor":{},"__proto__":null}');
  assert.equal(r.rows[0].path,'$["a.b"]');
  assert.equal(r.differences,1);
});

test('Индекс массива и лишний элемент', () => {
  const r=compare('[{"a":1}]','[{"a":false},{}]');
  assert.deepEqual(r.rows.map(x=>x.path),['$[0].a','$[1]']);
});

test('Предел на вывод не скрывает итоговое число', () => {
  const r=compare('[]', JSON.stringify(Array(70).fill(0)));
  assert.equal(r.differences,70); assert.equal(r.rows.length,40);
});

test('Нельзя принять неверный документ за отсутствие отличий', () => {
  for (const x of ['','null','42','{"a":00042}','[1,]','['.repeat(33)+']'.repeat(33),
    JSON.stringify(Array(5001).fill(1)),JSON.stringify(['a'.repeat(65536)])]) assert.throws(()=>compare(x,'{}'));
  assert.equal(cli('sample.json','absent.json').status,2);
  assert.equal(cli('sample.json').status,2);
});

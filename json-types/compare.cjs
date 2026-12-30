'use strict';

// Compare the shape of two local JSON samples. No I/O, no object merges.
function compareJsonShape(reference, candidate) {
  'use strict';
  const sizeLimit = 65536, depthLimit = 32, nodeLimit = 5000, displayLimit = 40;
  function parse(raw, field) {
    const fail = message => { throw new Error(field + '. ' + message); };
    if (typeof raw !== 'string' || !raw.trim()) fail('Добавьте JSON.');
    if (raw.length > sizeLimit) fail('Сократите фрагмент до 65 536 символов.');
    let parsed;
    try { parsed = JSON.parse(raw); }
    catch { fail('Ошибка синтаксиса. Проверьте двойные кавычки, запятые, скобки и нули в начале числа.'); }
    // A normal parse silently keeps the last duplicate. Walk the valid token stream
    // before comparing keys, including keys written with JSON Unicode escapes.
    const stack = [];
    let count = 0;
    for (const match of raw.matchAll(/"(?:[^"\\]|\\.)*"|[{}\[\]]|[^\s,:{}\[\]"]+/g)) {
      const token = match[0];
      if (token === '}' || token === ']') {
        stack.pop();
        continue;
      }
      if (token[0] === '"' && /^\s*:/.test(raw.slice(match.index + token.length))) {
        const key = JSON.parse(token);
        const keys = stack[stack.length - 1];
        if (keys.has(key)) fail('В одном объекте повторяется имя поля. Устраните повтор и проверьте ещё раз.');
        keys.add(key);
        continue;
      }
      count += 1;
      if (count > nodeLimit) fail('Возьмите фрагмент до 5 000 значений.');
      if (token === '{' || token === '[') {
        stack.push(new Set());
        if (stack.length > depthLimit) fail('Нужно не более 32 уровней вложенности.');
      }
    }
    if (parsed === null || typeof parsed !== 'object') fail('Нужен объект или массив на верхнем уровне.');
    return parsed;
  }
  const expected = parse(reference, 'Образец');
  const actual = parse(candidate, 'Выгрузка');
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
  const kind = value => value === null ? 'null' : Array.isArray(value) ? 'массив' :
    ({object:'объект', number:'число', string:'строка', boolean:'логическое значение'})[typeof value];
  const rows = [];
  let differences = 0;
  function add(parts, left, right) {
    differences += 1;
    if (rows.length === displayLimit) return;
    const path = parts.reduce((p, k) => p + (typeof k === 'number' ? '[' + k + ']' :
      (/^[A-Za-zА-Яа-яЁё_][A-Za-zА-Яа-яЁё_0-9]*$/.test(k) ? '.' + k : '[' + JSON.stringify(k) + ']')), '$');
    rows.push({path, left, right});
  }
  function walk(a, b, parts) {
    const left = kind(a), right = kind(b);
    if (left !== right) {
      add(parts, left, right);
    } else if (left === 'массив') {
      for (let i = 0; i < Math.max(a.length, b.length); i++) {
        const at = [...parts, i];
        if (i >= a.length) add(at, 'нет элемента', kind(b[i]));
        else if (i >= b.length) add(at, kind(a[i]), 'нет элемента');
        else walk(a[i], b[i], at);
      }
    } else if (left === 'объект') {
      for (const key of Object.keys(a)) {
        const at = [...parts, key];
        if (own(b, key)) walk(a[key], b[key], at);
        else add(at, kind(a[key]), 'нет поля');
      }
      for (const key of Object.keys(b)) {
        if (!own(a, key)) add([...parts, key], 'нет поля', kind(b[key]));
      }
    }
  }
  walk(expected, actual, []);
  return {differences, rows};
}

const {readFileSync,statSync}=require('node:fs');
const {TextDecoder}=require('node:util');

function fromFile(name) {
  const stats = statSync(name);
  if (!stats.isFile() || stats.size > 262147) throw new Error('size or file type');
  return new TextDecoder('utf-8', {fatal:true}).decode(readFileSync(name));
}

function run(args) {
  if (args.length !== 2) {
    console.error('node compare.cjs sample.json export.json');
    return 2;
  }
  let sample, actual;
  try { sample = fromFile(args[0]); actual = fromFile(args[1]); }
  catch {
    console.error('Нужны два небольших обычных файла в UTF-8.');
    return 2;
  }
  try {
    const output = compareJsonShape(sample, actual);
    console.log(JSON.stringify(output, null, 2));
    return output.differences === 0 ? 0 : 1;
  } catch (e) {
    console.error(e.message);
    return 2;
  }
}

if (require.main === module) process.exitCode = run(process.argv.slice(2));
module.exports = {compareJsonShape};

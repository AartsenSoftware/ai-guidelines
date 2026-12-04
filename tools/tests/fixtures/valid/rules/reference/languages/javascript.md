# JavaScript reference

## JS-SEC-001

`eval` and `new Function` run their argument with the full privileges of the page or process.

```js
// Avoid: AES-GCM-256 or any other token in a code block is not read as a rule reference.
eval(request.query.expression);
```

# CT-001 verification

Inspected all five task briefs and their implementations in `_shared/prototyper`. All automated checks passed. Each PowerShell block starts at the worktree root.

## Checker

```powershell
Set-Location _shared/prototyper
$env:TEMP = $env:TMP = $PWD.Path
$env:PYTHONDONTWRITEBYTECODE = '1'
python check.py 1 2 3 4 5
```

```text
Task 1: PASS
Task 2: PASS
Task 3: PASS
Task 4: PASS
  This looks at the text of the page only. The list at the end of tasks/5_page.md has to be done by a person.
Task 5: PASS
```

Exit code 0.

## Static checks

```powershell
Set-Location _shared/prototyper
python -B -c "from pathlib import Path; from html.parser import HTMLParser; files='clip_index.py suggest.py tune.py picker_server.py'.split(); [compile(Path(f).read_bytes(),f,'exec') for f in files]; print('Python syntax OK:', *files); ids=[]; p=HTMLParser(); p.handle_starttag=lambda t,a: ids.extend(v for k,v in a if k=='id'); p.feed(Path('picker.html').read_text(encoding='utf8')); p.close(); assert len(ids)==len(set(ids)); print('Unique static HTML ids:',len(ids))"
node -e "const h=require('fs').readFileSync('picker.html','utf8'); new (require('vm').Script)(h.split('<script>')[1].split('</script>')[0]); console.log('Inline JS syntax OK')"
```

```text
Python syntax OK: clip_index.py suggest.py tune.py picker_server.py
Unique static HTML ids: 13
Inline JS syntax OK
```

Exit code 0.

## Task 5 manual checks

Browser session: `http://localhost:8766/`, served by `picker_server.py` from the sample source directory.

- Opened the picker and confirmed the six trial slots were visible by default.
- Entered `jessica` and clicked **Save my picks**.
- Confirmed the page reported `Saved .../_shared/prototyper/sample/jessica/prototype.json` and `6 of 19 slots`.
- The sample has no picture files; the server returned 404s and the page fell back to clip titles as intended.
- Turned trial mode off and confirmed `19 of 19 slots`.
- Picked the `Cross` card and confirmed it remained picked after changing the style control.
- Moved the first hit-frame slider to its limit and confirmed the damage warning appeared; **Reset** cleared the warning and restored the original value.

Still unverified:

- Check keyboard operation, layout at 1000 px, clip filters, missing pictures and the unsaved changes prompt.

The saved-pick load was then tested in the preview pane: entering `jessica` opened `Load saved picks for jessica?`; clicking **OK** changed the status to `Loaded jessica` and restored `6 of 19 slots`.

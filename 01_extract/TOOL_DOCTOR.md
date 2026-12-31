# Check tools before extraction

Save this example as `tools.json` in the repository root and run
`python 01_extract/tool_doctor.py tools.json` with your extraction Python.

```json
{
  "tools": [
    {
      "name": "Python",
      "executable": "python",
      "required": true,
      "install_url": "https://www.python.org/downloads/",
      "expected_version": "3.x",
      "verify": "python --version",
      "manual": "Ask a collaborator to export the files and open the exported folder directly."
    }
  ]
}
```

List tools in reading order. Use a bare executable name or replace
`"executable": "python"` with a top-level import such as `"module": "PIL"`.
Only `required` may be omitted. It defaults to true.

* **OK** means found on PATH or discoverable in the current Python. Check the version yourself.
* **MISSING** means a required tool was absent (exit 1).
* **OPTIONAL** means an absent tool with `"required": false`. Exit is 0 if all required tools were found.

Unreadable or invalid manifests return 2. The doctor never runs listed commands,
opens URLs, downloads or installs anything. The manifest author supplies the
official HTTPS link and instructions. Review both before using them.

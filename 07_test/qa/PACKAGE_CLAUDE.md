# FightingEngine Creator Toolbox QA package

This file is copied into a generated QA package. It is for a tester who can install FightingEngine and report what they see; it does not replace the repository's public QA4 runbook.

## Before play

1. Open `START_HERE.html`.
2. Run the package's file check.
3. Confirm FightingEngine 0.1.0 is installed.
4. Record the package version, engine version, Windows version, and graphics card.

## Test and record

1. Open the match pack in the FightingEngine editor.
2. Run the short checklist first, then the relevant full checklist.
3. For every issue record the fighter, opponent, input, observed result, expected result, frequency, and whether it was seen in the editor or only in a simulator.
4. Save results in the package's `Checklists` folder.
5. Do not report a simulator result as editor confirmation.

## Returning results

Use the package's dry-run submission command. Show the complete file list and explain that public submissions remain visible after a pull request closes. Send only after the tester explicitly agrees. If the tester does not want a GitHub account, return the `Results` folder to the maintainer through a private channel.

## Safety

Never add game files, extracted commercial assets, engine files, credentials, private paths, or generated projects to a pull request. Do not change the fixed package contents while testing. Report failures instead of repairing the package during the same run.

For repository work, leave the package and use the current checkout's `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, and `_shared/qa4_fresh_install_runbook.md`.

# FPL Reminder

[![Tests](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml/badge.svg)](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml)

**An email before every Fantasy Premier League deadline, and a phone app with the same information. Both show who in my team is injured. Built in Power Automate and Power Apps.**

<img src="docs/fpl-reminder.png" alt="The email and the app side by side, with the deadline, two players to check and the fixtures">

*The deadline and fixtures are real. The two injuries are made up, so my own team is not shown. Both pictures come from [the web page](https://kristofferm1996.github.io/fpl-reminder/), and the app there is a copy of the one in Power Apps.*

The email flow runs in the cloud every morning at 8 and writes to me when the deadline is less than 24 hours away.

## [Injure a player, and see the email change](https://kristofferm1996.github.io/fpl-reminder/)

The page runs the same flow files in your browser, so you do not need a Microsoft account. You can also open each step and see its result.

`Power Automate` · `Power Apps` · `Power Fx` · `REST API` · `JSON` · `Outlook.com` · `Python` · `GitHub Actions`

## How it works

<img src="docs/flow.png" alt="A finished run in Power Automate, where every step has a green tick" width="640">

1. Get all gameweeks, clubs and players from FPL's public API.
2. Find the next deadline. Stop here if it is not soon.
3. Get my team and the fixtures, and keep the players who are injured, doubtful or suspended.
4. Write the email and send it.

The app uses a second flow with the same steps, but it answers the app instead of sending an email. The app asks for new data when it opens and when I tap **Refresh**. A timer keeps the countdown moving in between.

## Choices I can explain

- **No loops.** `Filter array` and `Select` go through all the players in one step each. A loop would use one action for every player.
- **If my team cannot be read, the email says so.** It must not say that everyone is fit just because the list is empty.
- **Norwegian time, also in summer.** FPL gives the time in UTC, and the flow converts it.
- **No email after the last gameweek**, when there is no next deadline.
- **The pictures in the email are PNG files on the web page.** Email programs do not show SVG. Each file is named after FPL's own club code, which stays the same every season.
- **The app does not talk to FPL itself.** The flow gets almost 2 MB from FPL and sends the app only what it shows.
- **The flows and the app are text files.** [`flow.json`](flow.json), [`app/flow.json`](app/flow.json) and [`app/screen.yaml`](app/screen.yaml) show every step and formula, so changes can be reviewed like other code.

## Testing a flow

A flow is hard to test in Power Automate, because you would have to wait for a real deadline. [`simulate.py`](simulate.py) runs the same flow files on a PC with made-up data and any date. It knows only what these flows use, and stops if it meets something else. The tests cover the cases above.

The simulator is my own copy of how Power Automate behaves, so it does not replace a real run. The picture of the flow shows a real one. To run the tests:

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

The web page uses the simulator with a small saved copy of FPL's data. `scripts/save_fpl.py` makes a new one. The app on the page is a copy drawn for the web.

The app's screen has no automatic tests. I tried the published app with real data on a PC, not on a phone yet.

## Use it yourself

You need a Power Automate license that includes the HTTP action, and a Power Apps license for the app. I use the free trials. [The setup guide](docs/setup.md) has the steps.

## Limits

- The colours for a promoted club must be added in `app/screen.yaml`, and `scripts/make_pictures.py` must run again.
- FPL shows others the team from the last gameweek. Transfers made after that are not included.
- After the last gameweek, the app shows an error message until FPL opens the next season.
- FPL's API is public but has no documentation, so it can change without notice.
- The flows and the app stop when the trials end, unless there is a license.

The code was written with AI coding agents. Not connected to the Premier League.

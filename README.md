# FPL Reminder

[![Tests](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml/badge.svg)](https://github.com/KristofferM1996/fpl-reminder/actions/workflows/tests.yml)

**An email before every Fantasy Premier League deadline, and a phone app, that tell me who in my team is injured.**

On the day of a deadline, I get one email in the morning and a last check in the last three hours. The flow runs in the cloud, so my PC can be off.

## [Injure a player, and see the email change](https://kristofferm1996.github.io/fpl-reminder/)

The page runs the same flow files in your browser, so you do not need a Microsoft account. You can also open each step and see its result.

<img src="docs/fpl-reminder.png" alt="The email and the app side by side, with the deadline, two players to check and the fixtures">

*The deadline and fixtures are real. The two injuries are made up, so my own team is not shown. Both pictures come from [the web page](https://kristofferm1996.github.io/fpl-reminder/), and the app there is a copy of the one in Power Apps.*

`Power Automate` · `Power Apps` · `Power Fx` · `REST API` · `JSON` · `Outlook.com` · `Python` · `GitHub Actions`

## How it works

<img src="docs/flow.png" alt="A finished run in Power Automate, where every step has a green tick" width="373">

*A real run. The last box holds the steps that find the injuries and send the email.*

1. Get all gameweeks, clubs and players from FPL's public API.
2. Find the next deadline. Stop here if it is not soon, or if the email is already sent.
3. Get my team and the fixtures, and keep the players who are injured, doubtful, suspended or without a match.
4. Write the email and send it. The least likely to play come first, and the bench last.

The app uses a second flow with the same steps, but it answers the app instead of sending an email. The app asks for new data when it opens and when I tap **Refresh**. A timer keeps the countdown moving in between, and gets the next gameweek when the deadline has passed.

## Try it

You need a Power Automate licence that includes the HTTP action, and a Power Apps licence for the app. I use the free trials. [The setup guide](docs/setup.md) has the steps.

## Choices worth explaining

- **No loops.** `Filter array` and `Select` go through all the players in one step each. A loop would use one action for every player.
- **It must not say that everyone is fit when it does not know.** The email says so if my team cannot be read, or if some of the players are missing from FPL's list. An unknown chance is shown as unknown, not as 0 %.
- **The injuries are sent even if the fixtures cannot be read.**
- **The flow runs five times a day, but sends each email once.** It looks for the subject in my sent emails first. If the run at 8 fails, the next one tries again.
- **After a Free Hit, it uses the team from before it.** A Free Hit team lasts for only one gameweek.
- **Norwegian time, also in summer.** FPL gives the time in UTC, and the flow converts it.
- **No email after the last gameweek**, when there is no next deadline.
- **The pictures in the email are PNG files on the web page.** Email programs do not show SVG. Each file is named after FPL's own club code, which stays the same every season.
- **The app does not talk to FPL itself.** The flow gets almost 2 MB from FPL and sends the app only what it shows.
- **The flows and the app are text files.** [`flow.json`](flow.json), [`app/flow.json`](app/flow.json) and [`app/screen.yaml`](app/screen.yaml) show every step and formula, so changes can be reviewed like other code.

## Tests

A flow is hard to test in Power Automate, because you would have to wait for a real deadline. [`simulate.py`](simulate.py) runs the same flow files on a PC with made-up data and any date. It knows only what these flows use, and stops if it meets something else. The tests cover the cases above, and what happens when FPL does not answer.

The simulator is my own copy of how Power Automate behaves, so it does not replace a real run. The picture of the flow shows a real one. To run the tests:

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

`scripts/check_page.py` uses the web page in Chrome like a visitor. The web page uses the simulator with a small saved copy of FPL's data. `scripts/save_fpl.py` makes a new one. The app on the page is a copy drawn for the web.

The app's screen has no automatic tests, other than a check that no bracket or text is left open. Both flows have run in Power Automate with real data. I ran the email flow twice, and the second run found the first email and sent nothing. I tried the first version of the app, only on a PC. The newest screen is not yet tried in Power Apps.

## Limits

- The colours for a promoted club must be added in `app/screen.yaml`, and `scripts/make_pictures.py` must run again. Until then, the app shows a grey shirt and the email has no picture. GitHub checks this every week.
- FPL shows others the team from the last gameweek. Transfers made after that are not included, and both the email and the app say which gameweek the team is from.
- Before the first deadline of a season, FPL does not show any teams. The email then asks me to check mine myself.
- FPL's API is public but has no documentation, so it can change without notice.
- The flows and the app stop when the trials end, unless there is a licence.

The code was written with AI coding agents. [MIT licence](LICENSE). The fonts have [their own licences](site/fonts/). Not connected to the Premier League.

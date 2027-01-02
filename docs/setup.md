# Set up FPL Reminder

You need:

- Python 3.12 or newer
- a Power Automate licence that includes the HTTP action
- a Power Apps licence, if you want the app
- an Outlook.com account to send the email from

The HTTP action is premium. I use the free trials.

## 1. Make the files

```
git clone https://github.com/KristofferM1996/fpl-reminder
cd fpl-reminder
python build.py --team 123456
```

Replace `123456` with your own team number. It is in the address of your FPL points page. The command makes two files in the folder `output`, and needs no other packages.

## 2. The email

In [Power Automate](https://make.powerautomate.com):

1. Choose **My flows**, **Import**, **Import Package (Legacy)**, and upload `output/fpl-reminder.zip`.
2. Connect Outlook.com, and import.
3. Open the box **Settings** and write your own email address. Save, and turn the flow on.

To try it at once, change `hours_before_deadline` in **Settings** to a high number such as `500`, save and choose **Run**. Change it back to `14` afterwards.

Then choose **Run** once more. It should not send a second email. If it does, open the step **Find earlier email** and choose your folder for sent emails from the list. To get the same email again, delete it from that folder.

If you have an older version of the flow, turn it off. An import makes a new flow, so you would get emails from both.

Power Automate can email you when a flow fails. Check that this is on in the details of the flow.

## 3. The app

1. Import `output/fpl-app-data.zip` in the same way, and turn the flow on. It needs no connection.
2. Open the flow, delete its last step and add **Respond to a Power App or flow** with a text output called `data`. Choose **fx** (Expression) for its value, write `string(outputs('App_data'))`, and save. The imported step looks the same, but Power Apps did not accept the flow until I had done this.
3. Make a blank phone app in Power Apps, and add the flow `FPLAppData` under **Power Automate**.
4. Copy everything in `app/screen.yaml`, select **Screen1** and press Ctrl+V. Set `OnVisible` on Screen1 to `Select(Refresh)`.
5. Choose **Preview** to try the app. Save and publish it when it works.

# Smog Purifier Planner

Built for Winter Hacks (Bharat Builds Tour, with AWS Builder Center).

**Live app:** https://index-6ilgn9.amplify.app/

**Planner API (AWS Lambda):** https://stokkeocd3lcv4jep4o53m2zlq0fuaym.lambda-url.ap-south-1.on.aws/?city=Delhi

## Who it is for (the stakeholders)

A family in a smoggy Indian city, such as Delhi in winter, that runs an air purifier at home. Running it on full all day wastes electricity. Running it too low on a bad evening leaves the air unclean.
This solution is designed for individuals and families who aim to minimize their electricity costs, operate their air purifiers efficiently, and prevent the wastage of electrical resources.
## Mechanism

You enter your city, your purifier's power and airflow (CADR), your electricity rate, your room size, and the hours you are at home. The app plans the next 24 hours of fan settings, hour by hour, and shows:

- a card for each time slot, with an AQI gauge, the fan speed, and the cost for that slot
- a total page with the cost of the plan, the saving compared with running full blast all day, and a 30-day projection
- a warning if your purifier is too small for your room in the worst hours

## Challenges and how they can be overcome

Outdoor air quality changes every hour, the readings are patchy, and the right fan speed depends on three things at once: how bad the air is, how big the room is, and how strong the purifier is. The planner:

1. sizes the fan from the room volume and the purifier's CADR (air changes per hour needed vs. available)
2. lowers the fan while nobody is home, and caps it at night for quiet, unless the air is extremely bad
3. fills gaps in the forecast and marks those hours as estimated
4. warns when the purifier cannot reach the air changes the room needs

## How it uses AWS

- **AWS Lambda** runs the planning logic and fetches the live forecast (Function URL, Mumbai region)
- **AWS Amplify** hosts the web page

## Data limitations

Air quality comes from the free Open-Meteo Air Quality API, which uses CAMS model data. It is a regional model, not a sensor in your street, so values can differ from local ground stations and from India's national AQI scale (this app uses the US AQI scale). Fan speeds and costs are rule-based estimates, not lab measurements.

Air quality data by Open-Meteo (CAMS).

## Files

- `index.html`: the web page (hosted on Amplify)
- `lambda_function.py`: the planner (deployed on Lambda)

## How you can run it yourself

1. Create a Lambda function (Python 3.12), paste in `lambda_function.py`, set the timeout to 15 seconds, and enable a Function URL with auth type NONE.
2. Put your Function URL in the `API` line of `index.html`.
3. Open `index.html` in a browser, or zip it and upload it to Amplify.

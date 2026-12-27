# 6. Add car seat recalls from NHTSA

Date: 2026-12-27

## Decision

We load child car seat recalls from NHTSA's
[recall files](https://www.nhtsa.gov/nhtsa-datasets-and-apis), all years. Daycares and
thrift stores handle car seats, and CPSC only covers a few of them.

## Why files and not the API

NHTSA's recall API needs a make, model and year for each question. The files hold every
recall and are renewed daily. We download both, keep the car seat rows and drop the rest:
253 recalls out of a much longer list.

Vehicles and tires are left out. They are checked by VIN or tire number, which NHTSA's
own site does well.

## Differences from the other sources

- One recall has a row for every model, so the rows are joined into one notice.
- All years are kept. Old seats still get donated.
- The files have no web address for a recall. We link to NHTSA's recall search with the
  campaign number filled in.
- Every notice is about a car seat. So "convertible car seat" alone isn't enough
  for a match, and the line also needs a brand or a model name.

A recall often covers only seats made between certain dates. The site asks people to
compare the model number and dates on the label with the notice.

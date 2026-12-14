# Use cases

```mermaid
flowchart LR
    D((Driver))
    P((Passenger))
    D --> A([Register and log in])
    P --> A
    D --> V([Manage vehicles])
    D --> R([Publish, edit, cancel, complete rides])
    D --> Q([Accept or reject requests])
    P --> S([Search rides])
    P --> B([Request or cancel seats])
    D --> E([View expenses and history])
    P --> E
```

## Driver

| Use case | Preconditions | Main flow | Alternatives |
| --- | --- | --- | --- |
| Register vehicle | Driver signed in | Enter details; vehicle saved | Duplicate plate or impossible capacity is refused |
| Publish ride | Has a vehicle | Enter route, date, time, seats, fuel | Past time, same stops or overlap is refused |
| Edit ride | Owns it; not departed | Change details; shares recalculated | Route, time and car locked once passengers are confirmed |
| Cancel ride | Owns it; not departed | Ride and its requests cancelled; passengers notified | |
| Accept request | Request pending; seats free | Seat reserved; shares recalculated | Full ride or passenger time clash is refused |
| Reject request | Request pending | Passenger notified; no seat used | |
| Complete ride | Departed | Ride and confirmed bookings completed | Pending requests are rejected |

## Passenger

| Use case | Preconditions | Main flow | Alternatives |
| --- | --- | --- | --- |
| Search | Signed in | Filter by places, date, seats; sort by time or cost | No match: suggestions to widen the search |
| Request seats | Ride open; no active request | Request saved as pending; driver notified | Too many seats or clashing confirmed trip is refused |
| Cancel booking | Active booking | Seat released; shares recalculated | Confirmed seat within 60 minutes of departure is refused |
| Track booking | Has a booking | See status; driver's number once confirmed | |
| Review expenses | Has bookings | See each split and totals | |

## Main scenario

1. A driver publishes a ride from Johar Town to the University of Lahore, fuel Rs. 1,200.
2. A passenger searches "johar" and sees an estimate of Rs. 600 for one seat.
3. The passenger requests the seat; it is pending and the ride still shows every seat free.
4. The driver accepts; free seats drop by one and the passenger's share is Rs. 600.
5. A second passenger is accepted; each share becomes Rs. 400.
6. Both passengers see the confirmed ride and the driver's number.

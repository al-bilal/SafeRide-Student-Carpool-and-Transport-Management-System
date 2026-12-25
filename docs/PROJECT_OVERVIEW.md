# Project overview

**Title:** SafeRide, a Student Carpool and Transport Management System
**Course:** Object-Oriented Programming semester project

## Background

A student travels from Johar Town to the University of Lahore every morning and has three spare
seats. Another student on the same road has no vehicle. SafeRide lets the first publish the trip
and the second request a seat, then keeps the seat count and fuel shares correct.

## Scope

In scope: accounts for two roles, vehicles, rides, search, booking requests and approval, fuel
estimate sharing, dashboards, history and notifications, through a web app and a CLI.

Out of scope: payments, GPS tracking, maps, identity or licence verification, and messaging.

## Actors

- **Driver:** a student with a vehicle who publishes rides.
- **Passenger:** a student who searches for rides and requests seats.

Each account has exactly one role.

## Core business rules

1. Departure and destination differ; departure is in the future and at most 90 days ahead.
2. A driver offers at most the vehicle's seats minus their own.
3. A driver or vehicle cannot have two scheduled rides within 90 minutes of each other.
4. A request holds no seat until accepted. Accepting reserves seats exactly once.
5. A passenger has at most one active request per ride and cannot be confirmed on two rides
   at the same time.
6. Confirmed seats may be cancelled up to 60 minutes before departure.
7. Once passengers are confirmed, a ride's route, time and vehicle are locked.
8. Fuel is split equally between the driver and each confirmed passenger seat. Passenger shares
   are rounded down to the paisa and the driver covers the remainder, so the parts add up exactly.
9. A ride can be completed only after it departs; unanswered requests are then rejected.

## Deliverables

Source code for the Python core, API, CLI and web app; automated tests; demo data; a runnable OOP
showcase; and this documentation.

# OOP concepts in SafeRide

All paths are under `backend/`. Run `python -m saferide.showcase` to watch these classes execute;
it prints the exact line number of each one.

## Classes and objects

Entities: `User`, `Driver`, `Passenger` (`saferide/domain/users.py`), `Vehicle`
(`domain/vehicle.py`), `Ride` (`domain/ride.py`), `Booking` (`domain/booking.py`), `Activity`
(`domain/activity.py`), `Session` (`domain/session.py`). Value object: `Expense`
(`domain/expense.py`). Service objects such as `BookingService` (`services/bookings.py`).

## Inheritance

```
Entity
├── User ── Driver, Passenger
├── Vehicle, Ride, Booking, Activity, Session
Repository ── JsonRepository ── UserRepository, VehicleRepository, RideRepository, ...
Service ── AuthenticationService, RideService, BookingService, ...
SafeRideError ── ValidationError ── DuplicateError
```

`Driver` and `Passenger` inherit all identity, validation and serialisation from `User` and add
only what differs.

## Encapsulation

- `Ride.available_seats` is a read-only property. Only `Ride.reserve_seats` and
  `Ride.release_seats` change it, and both enforce the limits.
- `Booking._move_to` checks `Booking.TRANSITIONS`, so a status can only follow a legal arrow.
  Callers use `accept()`, `reject()`, `cancel()` and `complete()`.
- `Ride.edit` and `Vehicle.update` validate every field before assigning any, so a rejected edit
  changes nothing.
- `Expense` is a frozen dataclass and cannot be altered after calculation.

## Polymorphism

- `User.capabilities()` and `User.describe()` are implemented differently by `Driver` and
  `Passenger`. `Service.require` (`services/base.py`) authorises any user through
  `actor.can(...)` without testing its type.
- `User.from_dict` builds whichever subclass matches the stored role, using a registry filled by
  `User.__init_subclass__`.
- `cli/menus.py`: `MENUS[type(user)]` selects `DriverMenu` or `PassengerMenu`; the loop in
  `Menu.run` is the same for both.
- `services/dashboard.py`: `DriverDashboardBuilder.build` and `PassengerDashboardBuilder.build`.
- `ExpenseCalculator` works with any `SplitStrategy`.

## Abstraction

| Abstract class | Contract | Implementations |
| --- | --- | --- |
| `Entity` (`domain/base.py`) | `to_dict`, `from_dict` | every entity |
| `User` | `role`, `capabilities`, `describe` | `Driver`, `Passenger` |
| `Repository[T]` (`repositories/base.py`) | add, get, list, update, remove | `JsonRepository` |
| `SplitStrategy` (`domain/expense.py`) | `split` | `EqualSplitStrategy` |
| `PasswordHasher` (`services/security.py`) | `hash`, `verify` | `Pbkdf2PasswordHasher` |
| `Menu` (`cli/menus.py`) | `actions` | `DriverMenu`, `PassengerMenu` |
| `DashboardBuilder` (`services/dashboard.py`) | `build` | driver and passenger builders |

## Composition and relationships

- `SafeRideApp.__init__` (`app.py`) composes the whole program from smaller objects.
- `Repositories` (`services/base.py`) holds one of each repository over a shared `Storage`.
- **Abstraction and polymorphism in persistence:** the abstract `Storage.transaction`
  (`repositories/storage.py`) fixes the steps, and `JSONStorage` and `PostgresStorage`
  (`repositories/postgres.py`) fill them in. Services cannot tell which one they use.
- `ExpenseCalculator` *has a* `SplitStrategy`; it does not inherit from one.
- A `Ride` belongs to a `Driver` and a `Vehicle`, and has `Booking`s, each from a `Passenger`.
  These links are stored as identifiers and joined into `RideView` and `BookingView`
  (`services/views.py`).

## Constructors and dataclasses

`Entity.__init__` assigns identity; subclasses call `super().__init__` and validate their own
fields, so an invalid object cannot exist. Dataclasses are used for immutable data: `Expense`,
`Settings`, `SearchCriteria`, `Dashboard`, `RideView`.

## Static methods, class methods and class variables

- Static: `User.validate_email`, `User.validate_phone`, `Vehicle.normalize_registration`,
  `Ride.validate_route`, `PasswordHasher.check_strength`, `SearchService.matches`.
- Class: `Entity.generate_id`, `User.from_dict`, `Repositories.over`, `Settings.from_environment`.
- Class variables: `ID_PREFIX`, `Vehicle.MAX_CAPACITY`, `Ride.TRIP_WINDOW`,
  `Booking.TRANSITIONS`, `BookingService.CANCELLATION_CUTOFF`,
  `AuthenticationService.SESSION_LIFETIME`, `SearchService.PAGE_SIZE`.

## Exception handling

`exceptions/__init__.py` defines `SafeRideError` and its subclasses. The domain raises them; the
API maps each class to an HTTP status in `api/application.py`; the CLI catches `SafeRideError` in
`Menu.run`. `repositories/json_repository.py` converts low-level parsing errors into
`StorageError`, and `JSONStorage.transaction` discards staged writes when anything is raised.

## Collections

- `dict`: record indexes in `Directory` (`services/views.py`); status codes in the API.
- `set` / `frozenset`: capabilities, `Booking.TRANSITIONS`, `Booking.ACTIVE`.
- `list`: query results, sorted and filtered in `SearchService.open_rides`.
- `tuple`: demo locations and showcase inputs.

## SOLID

- **Single responsibility:** rules in entities, use cases in services, I/O in repositories.
- **Open/closed:** add a `SplitStrategy` without editing `ExpenseCalculator`.
- **Liskov substitution:** any `User` subclass works wherever a `User` is expected.
- **Interface segregation:** `PasswordHasher` and `SplitStrategy` are tiny, focused interfaces.
- **Dependency inversion:** services receive repositories, clock, hasher and calculator. The
  concrete choices are made in one place, `SafeRideApp`. (Services are typed against the
  concrete JSON repositories for their query methods; swapping storage would mean providing
  classes with the same methods.)

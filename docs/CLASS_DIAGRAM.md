# Class diagram

## Domain model

```mermaid
classDiagram
    class Entity {
        <<abstract>>
        +id str
        +created_at datetime
        +generate_id()$ str
        +to_dict()* dict
        +from_dict(data)$ Entity
    }
    class User {
        <<abstract>>
        +full_name str
        +email str
        +student_id str
        +role()* Role
        +capabilities()* frozenset
        +describe()* str
        +can(capability) bool
        +validate_email(email)$ str
    }
    class Driver
    class Passenger
    class Vehicle {
        +owner_id str
        +registration_number str
        +seating_capacity int
        +update(details)
        +retire()
        +normalize_registration(value)$ str
    }
    class Ride {
        -available_seats int
        -status RideStatus
        +departure_at datetime
        +reserve_seats(count)
        +release_seats(count)
        +edit(details)
        +cancel()
        +complete(now)
        +overlaps(other) bool
    }
    class Booking {
        -status BookingStatus
        +seats int
        +expense_share Decimal
        +accept()
        +reject()
        +cancel()
        +complete()
    }
    class Activity
    class Session

    Entity <|-- User
    Entity <|-- Vehicle
    Entity <|-- Ride
    Entity <|-- Booking
    Entity <|-- Activity
    Entity <|-- Session
    User <|-- Driver
    User <|-- Passenger

    Driver "1" --> "0..*" Vehicle : owns
    Driver "1" --> "0..*" Ride : publishes
    Vehicle "1" --> "0..*" Ride : used for
    Ride "1" o-- "0..*" Booking : requests
    Passenger "1" --> "0..*" Booking : makes
```

## Expenses, services and persistence

```mermaid
classDiagram
    class SplitStrategy {
        <<abstract>>
        +split(total, seats)*
    }
    class EqualSplitStrategy
    class ExpenseCalculator {
        +calculate(ride_id, total, seats) Expense
    }
    class Expense {
        <<frozen dataclass>>
        +total Decimal
        +seat_share Decimal
        +driver_share Decimal
    }
    SplitStrategy <|-- EqualSplitStrategy
    ExpenseCalculator o-- SplitStrategy
    ExpenseCalculator ..> Expense : creates

    class Repository~T~ {
        <<abstract>>
        +add(entity)
        +get(id)
        +list_all()
        +update(entity)
        +remove(id)
    }
    class JsonRepository~T~
    class Storage {
        <<abstract>>
        +transaction()
        +read(collection)
        +write(collection, records)
    }
    Storage <|-- JSONStorage
    Storage <|-- PostgresStorage
    Repository <|-- JsonRepository
    JsonRepository <|-- UserRepository
    JsonRepository <|-- VehicleRepository
    JsonRepository <|-- RideRepository
    JsonRepository <|-- BookingRepository
    JsonRepository <|-- ActivityRepository
    JsonRepository <|-- SessionRepository
    JsonRepository o-- Storage

    class Service
    Service <|-- AuthenticationService
    Service <|-- UserService
    Service <|-- VehicleService
    Service <|-- RideService
    Service <|-- SearchService
    Service <|-- BookingService
    Service <|-- ExpenseService
    Service <|-- DashboardService
    Service <|-- ActivityService
    ExpenseService o-- ExpenseCalculator
    BookingService o-- ExpenseService
    RideService o-- ExpenseService
    SafeRideApp *-- Service
    SafeRideApp *-- Storage

    class SafeRideError
    SafeRideError <|-- ValidationError
    ValidationError <|-- DuplicateError
    SafeRideError <|-- AuthenticationError
    SafeRideError <|-- AuthorizationError
    SafeRideError <|-- NotFoundError
    SafeRideError <|-- VehicleError
    SafeRideError <|-- RideError
    SafeRideError <|-- BookingError
    SafeRideError <|-- StorageError
```

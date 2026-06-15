CREATE database RONALDO;
WITH TripWeights AS (
    SELECT 
        t.trip_id,
        t.route_id,
        t.driver_id,
        COALESCE(SUM(c.weight_kg * tc.quantity), 0) AS total_cargo_weight,
        v.load_capacity_kg
    FROM Trips t
    JOIN Vehicles v ON t.vehicle_id = v.vehicle_id
    LEFT JOIN TripCargo tc ON t.trip_id = tc.trip_id
    LEFT JOIN Cargo c ON tc.cargo_id = c.cargo_id
    GROUP BY t.trip_id, t.route_id, t.driver_id, v.load_capacity_kg
),
RouteStats AS (
    SELECT 
        route_id,
        COUNT(*) AS total_trips,
        SUM(total_cargo_weight) AS total_cargo_weight_kg,
        AVG(total_cargo_weight / load_capacity_kg) AS avg_load_ratio
    FROM TripWeights
    GROUP BY route_id
),
MostFrequentDriver AS (
    SELECT 
        route_id,
        driver_id,
        trips_count
    FROM (
        SELECT 
            route_id,
            driver_id,
            COUNT(*) AS trips_count,
            ROW_NUMBER() OVER (PARTITION BY route_id ORDER BY COUNT(*) DESC) AS rn
        FROM Trips
        GROUP BY route_id, driver_id
    ) AS ranked
    WHERE rn = 1
)
SELECT 
    r.route_id,
    r.from_city,
    r.to_city,
    COALESCE(rs.total_trips, 0) AS total_trips,
    COALESCE(rs.total_cargo_weight_kg, 0) AS total_cargo_weight_kg,
    COALESCE(rs.avg_load_ratio, 0) AS avg_load_ratio,
    d.full_name AS most_frequent_driver
FROM Routes r
LEFT JOIN RouteStats rs ON r.route_id = rs.route_id
LEFT JOIN MostFrequentDriver mfd ON r.route_id = mfd.route_id
LEFT JOIN Drivers d ON mfd.driver_id = d.driver_id
ORDER BY r.route_id;
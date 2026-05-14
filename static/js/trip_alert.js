function checkTripAlerts() {
    fetch("/check_trip_alerts")
        .then(response => response.json())
        .then(data => {
            if (data.status === "success" && data.trips.length > 0) {

                data.trips.forEach(trip => {

                    let alertKey = "trip_started_" + trip.id;

                    if (!localStorage.getItem(alertKey)) {

                        alert("Bus ready hai. Ready ho jao! Trip No: " + trip.trip_no);

                        localStorage.setItem(alertKey, "shown");
                    }

                });
            }
        })
        .catch(error => {
            console.log("Trip alert check error:", error);
        });
}

setInterval(checkTripAlerts, 10000);
checkTripAlerts();
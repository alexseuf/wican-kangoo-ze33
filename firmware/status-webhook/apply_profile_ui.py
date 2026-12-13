#!/usr/bin/env python3
"""Native browser profile editor: retain grouped requests and explicit local profiles."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"main/homepage_full.html"
s=p.read_text()
def edit(old,new):
    global s
    if s.count(old)!=1:
        raise SystemExit(f"profile UI anchor {s.count(old)}: {old[:100]!r}")
    s=s.replace(old,new,1)
edit('<button onclick="fetchVehicleProfiles()" style="margin-left: 5px;">Get Latest</button>',
     '<button onclick="fetchVehicleProfiles()" style="margin-left: 5px;">Get Latest</button><button type="button" onclick="loadLocalKangooCatalog()">Kangoo profiles (local)</button>')
edit('let latest_car_models = null;', '''let latest_car_models = null;
        async function loadLocalKangooCatalog() {
            try {
                const results = await Promise.all(['/kangoo-profile.json','/kangoo-cells.json','/kangoo-counters.json'].map(async url => {
                    const response = await fetch(url);
                    if (!response.ok) throw new Error('Local catalog unavailable');
                    return response.json();
                }));
                const standard = results[0].cars[0];
                standard.car_model = 'Renault: Kangoo Z.E. 33 - Standard';
                const extended = results[1].cars[0];
                const counters = results[2].cars[0];
                const select = document.getElementById('car_model');
                const selected = select.value;
                const current = Array.from(select.options).map(o => o.value);
                const stored = latest_car_models?.cars || [];
                const cars = stored.filter(c => ![standard.car_model,extended.car_model,counters.car_model].includes(c.car_model));
                cars.push(standard,extended,counters);
                latest_car_models = {cars};
                for (const car of [standard,extended,counters]) {
                    if (!current.includes(car.car_model)) {
                        const option = document.createElement('option');
                        option.value=car.car_model;
                        option.text=car.car_model;
                        select.appendChild(option);
                    }
                }
                select.value=selected;
                showNotification('Local profiles available. Select deliberately while disconnected from vehicle.','green');
            } catch(error) {
                showNotification('Local profile load failed','red');
            }
        }''')
# Keep original single-parameter serialization for other profiles. The
# experimental grouped profile uses exactly the same PID and initialization
# for all members of each group. Preserve insertion order.
edit('''            fetch('/store_car_data', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ cars: [carData] })
            }).then(response => response.text())
            .then(data => console.log('Success:', data))
            .catch(error => console.error('Error:', error));''','''            const withCounters = carModelValue === "Renault: Kangoo Z.E. 33 - Cells + BMS counters (experimental)";
            if (carModelValue === "Renault: Kangoo Z.E. 33 - Cells (experimental)" || withCounters) {
                const grouped = new Map();
                for (const entry of carData.pids) {
                    const key = JSON.stringify([entry.pid,entry.pid_init]);
                    if (!grouped.has(key)) grouped.set(key,{pid:entry.pid,pid_init:entry.pid_init,parameters:[]});
                    grouped.get(key).parameters.push(...entry.parameters);
                }
                carData.pids = Array.from(grouped.values());
                for (const [pid,count] of [["2141",62],["2142",34],["2104",4],...(withCounters?[["2166",2],["2161",1]]:[])]) {
                    const groups=carData.pids.filter(p => p.pid===pid);
                    if (groups.length!==1 || groups[0].parameters.length!==count ||
                        new Set(groups[0].parameters.map(p=>p.name)).size!==count)
                        throw new Error("Invalid grouped Kangoo PID "+pid);
                }
            }''')
# Write only after the remaining form validation. Await both responses.
edit("            // Send to server\n            await fetch('store_auto_data', {",'''            // Save grouped catalog before the referencing settings.
            const savedProfile = await fetch('/store_car_data', {
                method: 'POST',
                headers: {'Content-Type':'application/json'},
                body: JSON.stringify({cars:[carData]})
            });
            if (!savedProfile.ok) throw new Error("Vehicle profile save failed");
            const savedSettings = await fetch('store_auto_data', {''')
edit('''            .then(response => response.text())
            .then(result => {
                showNotification("Settings saved successfully", "green");
                document.querySelector(".store").disabled = true;
                document.getElementById("custom_pid_store").disabled = true;
            })
            .catch(error => {
                showNotification("Error saving settings: " + error.message, "red");
                return false;
            });''','''            ;
            if (!savedSettings.ok) throw new Error("AutoPID settings save failed");
            showNotification("Settings saved successfully", "green");
            document.querySelector(".store").disabled = true;
            document.getElementById("custom_pid_store").disabled = true;''')
# Preserve current model on the initial asynchronous reads. Load AutoPID
# settings only when saved vehicle catalog options are available.
edit('''                var modifiedObj = { "supported": carModels };
                loadCarModels(modifiedObj);''','''                latest_car_models = obj;
                var modifiedObj = { "supported": carModels };
                loadCarModels(modifiedObj);''')
edit('''                toggleStandardPIDOptions();
            }
        };
        xhttp.open("GET", "/load_auto_pid_car_data");''','''                toggleStandardPIDOptions();
            }
            loadautoPID();
        };
        xhttp.open("GET", "/load_auto_pid_car_data");''')
edit('''			loadautoPIDCarData();
            loadautoPID();''','''			loadautoPIDCarData();''')
# Selecting the placeholder must not erase the existing rows.
edit('''                // Clear existing entries
                document.querySelector('.specific-pid-entries').innerHTML = '';
                
                const selectedModel = this.value;
                if (latest_car_models && Array.isArray(latest_car_models.cars)) {
                    const selectedCar = latest_car_models.cars.find(car => car.car_model === selectedModel);
                    const specificInitElement = document.getElementById("specific_init");''','''                const selectedModel = this.value;
                if (latest_car_models && Array.isArray(latest_car_models.cars)) {
                    const selectedCar = latest_car_models.cars.find(car => car.car_model === selectedModel);
                    if (!selectedCar) return;
                    document.querySelector('.specific-pid-entries').innerHTML = '';
                    const specificInitElement = document.getElementById("specific_init");''')
p.write_text(s)

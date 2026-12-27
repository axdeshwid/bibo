// Continuous development counter: time since 25 December 2026 (UTC+3).

(function () {
    "use strict";

    var counter = document.querySelector("[data-dev-counter]");
    if (!counter) {
        return;
    }
    var start = Date.parse(counter.getAttribute("data-start"));
    if (isNaN(start)) {
        return;
    }
    var fields = {
        days: counter.querySelector("[data-dev-days]"),
        hours: counter.querySelector("[data-dev-hours]"),
        minutes: counter.querySelector("[data-dev-minutes]"),
        seconds: counter.querySelector("[data-dev-seconds]")
    };
    if (!fields.days || !fields.hours || !fields.minutes || !fields.seconds) {
        return;
    }

    function pad(value) {
        return value < 10 ? "0" + value : String(value);
    }

    function setUnit(name, amount, padded) {
        fields[name].textContent = padded ? pad(amount) : String(amount);
        var label = counter.querySelector('[data-dev-label="' + name + '"]');
        if (label) {
            var singular = label.getAttribute("data-singular");
            var plural = label.getAttribute("data-plural");
            var text = amount === 1 ? singular : plural;
            if (text && label.textContent !== text) {
                label.textContent = text;
            }
        }
    }

    function render() {
        var elapsed = Math.max(0, Math.floor((Date.now() - start) / 1000));
        var days = Math.floor(elapsed / 86400);
        var hours = Math.floor((elapsed % 86400) / 3600);
        var minutes = Math.floor((elapsed % 3600) / 60);
        var seconds = elapsed % 60;
        setUnit("days", days, false);
        setUnit("hours", hours, true);
        setUnit("minutes", minutes, true);
        setUnit("seconds", seconds, true);
    }

    function tick() {
        render();
        window.setTimeout(tick, 1000 - (Date.now() % 1000));
    }

    tick();
})();

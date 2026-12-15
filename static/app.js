// İstemci tarafı etkileşimler:
// 1) Segmented pill butonlarını gizli <select> alanlarıyla senkronize eder
// 2) Doldurulan alan sayacını canlı günceller
// 3) Alan bazlı anlık doğrulama yapar (asıl güvenlik doğrulaması sunucudadır)
(function () {
  const form = document.getElementById("predict-form");
  if (!form) return;

  const controls = Array.from(form.querySelectorAll("input, select"));
  const counter = document.getElementById("filled-counter");
  const fmt = (v) => (Number.isInteger(v) ? String(v) : String(v));

  function updateCounter() {
    if (!counter) return;
    const filled = controls.filter((el) => el.value.trim() !== "").length;
    counter.textContent = `${filled} / ${controls.length} alan dolu`;
    counter.classList.toggle("is-complete", filled === controls.length);
  }

  function validateField(el) {
    const label = el.dataset.label;
    const raw = el.value.trim();
    let msg = "";

    if (raw === "") {
      msg = `'${label}' alanı boş bırakılamaz.`;
    } else if (el.tagName === "INPUT") {
      const num = Number(raw.replace(",", "."));
      const min = Number(el.dataset.min);
      const max = Number(el.dataset.max);
      const unit = el.dataset.unit ? " " + el.dataset.unit : "";
      if (Number.isNaN(num)) {
        msg = `'${label}' sayısal bir değer olmalıdır (girdiğiniz: '${raw}').`;
      } else if (el.dataset.integer === "1" && !Number.isInteger(num)) {
        msg = `'${label}' tam sayı olmalıdır (girdiğiniz: ${raw}).`;
      } else if (num < min || num > max) {
        msg = `'${label}' ${fmt(min)} ile ${fmt(max)}${unit} arasında olmalıdır (girdiğiniz: ${raw}).`;
      }
    }

    const field = el.closest(".field");
    field.classList.toggle("has-error", msg !== "");
    field.querySelector(".error-msg").textContent = msg;
    return msg === "";
  }

  // Segmented pill butonları
  form.querySelectorAll(".seg-group").forEach((group) => {
    const select = document.getElementById(group.dataset.target);
    if (!select) return;
    const buttons = Array.from(group.querySelectorAll(".seg-btn"));

    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        select.value = btn.dataset.value;
        buttons.forEach((b) => b.classList.toggle("is-active", b === btn));
        validateField(select);
        updateCounter();
      });
    });
  });

  controls.forEach((el) => {
    el.addEventListener("blur", () => validateField(el));
    el.addEventListener("input", updateCounter);
    el.addEventListener("change", () => {
      validateField(el);
      updateCounter();
    });
  });

  form.addEventListener("submit", (e) => {
    let firstInvalid = null;
    controls.forEach((el) => {
      if (!validateField(el) && !firstInvalid) firstInvalid = el;
    });
    if (firstInvalid) {
      e.preventDefault();
      const target = firstInvalid.closest(".field");
      target.scrollIntoView({ behavior: "smooth", block: "center" });
      if (firstInvalid.offsetParent !== null) {
        firstInvalid.focus();
      }
    }
  });

  updateCounter();
})();

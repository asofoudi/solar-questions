import streamlit as st
from dataclasses import dataclass
from typing import Optional, List, Tuple
from math import isfinite

st.set_page_config(
    page_title="Ερωτηματολόγιο Ηλιακού Θερμοσίφωνα",
    page_icon="☀️",
    layout="centered",
)

st.title("☀️ Ερωτηματολόγιο Ηλιακού Θερμοσίφωνα")
st.markdown(
    "Συμπληρώστε τις παρακάτω πληροφορίες ώστε να μπορέσουμε "
    "να σας προτείνουμε κατάλληλο ηλιακό θερμοσίφωνα και, αν χρειάζεται, "
    "να υπολογίσουμε ενδεικτικό κόστος εγκατάστασης."
)

st.markdown("---")

# =========================
# Δομές δεδομένων
# =========================
@dataclass
class SolarModel:
    brand: str          # "Delta Solar" ή "Calpak"
    capacity: int       # λίτρα
    area: float         # m² συλλέκτη
    type: str           # "2πλής", "3πλής", "3πλής ΑΘ", "" (για Calpak)
    price: float        # τιμή voucher (με ΦΠΑ)


# Delta Solar – οικονομική σειρά (τιμές Voucher)
DELTA_MODELS: List[SolarModel] = [
    SolarModel("Delta Solar", 120, 1.95, "2πλής", 888.00),
    SolarModel("Delta Solar", 120, 1.95, "3πλής", 950.00),
    SolarModel("Delta Solar", 150, 1.95, "2πλής", 906.00),
    SolarModel("Delta Solar", 150, 1.95, "3πλής", 968.00),
    SolarModel("Delta Solar", 150, 2.24, "2πλής", 933.00),
    SolarModel("Delta Solar", 150, 2.24, "3πλής", 995.00),
    SolarModel("Delta Solar", 170, 2.52, "2πλής", 995.00),
    SolarModel("Delta Solar", 170, 2.52, "3πλής", 1058.00),
    SolarModel("Delta Solar", 200, 3.10, "2πλής", 1151.00),
    SolarModel("Delta Solar", 200, 3.10, "3πλής", 1214.00),
    SolarModel("Delta Solar", 200, 4.00, "2πλής", 1240.00),
    SolarModel("Delta Solar", 200, 4.00, "3πλής", 1303.00),
    # 3πλής ΑΘ για αντλία θερμότητας
    SolarModel("Delta Solar", 170, 2.58, "3πλής ΑΘ", 1196.00),
    SolarModel("Delta Solar", 200, 3.10, "3πλής ΑΘ", 1366.00),
]

# Calpak – 2 τελευταία της λίστας
CALPAK_MODELS: List[SolarModel] = [
    SolarModel("Calpak", 160, 2.13, "", 1380.00),
    SolarModel("Calpak", 200, 3.06, "", 1760.00),
]


# =========================
# Helper functions
# =========================
def pick_capacity_from_people(people: int) -> int:
    if people <= 2:
        return 120
    elif people <= 4:
        return 150
    elif people == 5:
        return 170
    else:
        return 200


def pick_delta_model(base_capacity: int, triple_mode: str, bad_orientation: bool) -> SolarModel:
    """
    triple_mode:
      - "none"   -> 2πλής
      - "boiler" -> 3πλής
      - "hp"     -> 3πλής ΑΘ
    bad_orientation: True -> προτιμούμε μεγαλύτερη επιφάνεια όπου υπάρχει (150 & 200)
    """
    if triple_mode == "hp":
        # 3πλής ΑΘ: 170 & 200 lt
        candidates = [m for m in DELTA_MODELS if m.type == "3πλής ΑΘ"]
        # πάρε την μικρότερη χωρητικότητα >= base_capacity
        suitable = [m for m in candidates if m.capacity >= base_capacity]
        if not suitable:
            suitable = candidates
        return sorted(suitable, key=lambda m: m.capacity)[0]

    if triple_mode == "boiler":
        wanted_type = "3πλής"
    else:
        wanted_type = "2πλής"

    candidates = [m for m in DELTA_MODELS if m.type == wanted_type and m.capacity == base_capacity]
    if not candidates:
        # fallback: βρες πιο κοντινό capacity
        candidates = [m for m in DELTA_MODELS if m.type == wanted_type]
        candidates = sorted(candidates, key=lambda m: abs(m.capacity - base_capacity))

    # Αν έχουμε παραπάνω της μίας επιφάνειας (150 & 200), διάλεξε με βάση orientation
    if len(candidates) > 1:
        if bad_orientation:
            # πάρε τη μεγαλύτερη επιφάνεια
            return sorted(candidates, key=lambda m: m.area, reverse=True)[0]
        else:
            # πάρε τη μικρότερη επιφάνεια
            return sorted(candidates, key=lambda m: m.area)[0]

    return candidates[0]


def pick_calpak_model(people: int) -> SolarModel:
    """
    Για Calpak:
      - έως 4 άτομα -> 160 lt
      - 5+ άτομα    -> 200 lt
    """
    if people <= 4:
        cap = 160
    else:
        cap = 200
    candidates = [m for m in CALPAK_MODELS if m.capacity == cap]
    return candidates[0]


def apply_program_discount(price: float, has_program: bool) -> float:
    """
    Αν ΔΕΝ υπάρχει πρόγραμμα -> -5% έκπτωση.
    Αν υπάρχει πρόγραμμα -> τιμή όπως είναι (Voucher).
    """
    if has_program:
        return price
    return round(price * 0.95)


def calc_install_cost(
    mounting: str,
    wants_install: bool,
    replace_old: str,
    need_crane: str,
    has_hot_cold_stubs: Optional[str],
) -> float:
    if not wants_install:
        return 0.0

    # Βάση εργασίας
    if mounting == "Κεραμοσκεπή":
        cost = 250.0
    else:  # Πλάκα ή Έδαφος
        cost = 200.0

    # Αποξήλωση παλιού ηλιακού
    if replace_old == "Ναι":
        cost += 40.0

    # Γερανός
    if need_crane == "Ναι":
        cost += 80.0

    # Δεν υπάρχουν αναμονές ζεστού/κρύου
    if has_hot_cold_stubs == "Όχι":
        cost += 80.0

    return cost


def calc_monthly_payment(principal: float, annual_rate: float = 0.13, months: int = 36) -> float:
    """
    Τυπικός υπολογισμός δόσης με σταθερό επιτόκιο (annuity).
    """
    if principal <= 0 or months <= 0:
        return 0.0
    r = annual_rate / 12.0
    if abs(r) < 1e-9:
        return principal / months
    payment = principal * r / (1 - (1 + r) ** (-months))
    return payment


# =========================
# ΦΟΡΜΑ ΕΡΩΤΗΣΕΩΝ
# =========================

st.subheader("1. Βασικά στοιχεία χρήσης & αγοράς")

people = st.number_input("Πόσα άτομα θα χρησιμοποιούν τον ηλιακό;", min_value=1, step=1, value=3)

mounting = st.radio(
    "Πού θα τοποθετηθεί ο ηλιακός;",
    ["Πλάκα (ταράτσα)", "Κεραμοσκεπή", "Έδαφος"],
)

purchase_mode = st.radio(
    "Η αγορά θα γίνει:",
    ["Με πρόγραμμα επιδότησης", "Με ίδια συμμετοχή"],
)

has_program = purchase_mode == "Με πρόγραμμα επιδότησης"

subsidy_rate = 0.0
if has_program:
    subsidy_choice = st.radio(
        "Τι ποσοστό επιδότησης έχετε;",
        ["50%", "60%", "Δεν γνωρίζω / δεν έχει οριστεί"],
        horizontal=True,
    )
    if subsidy_choice == "60%":
        subsidy_rate = 0.60
    else:
        subsidy_rate = 0.50
else:
    subsidy_choice = "—"

wants_installments = st.radio(
    "Σας ενδιαφέρει να γίνουν δόσεις;",
    ["Όχι", "Ναι"],
    horizontal=True,
)

monthly_pref = None
if wants_installments == "Ναι":
    monthly_pref = st.radio(
        "Πόσο περίπου θέλετε να είναι η μηνιαία δόση;",
        ["10–50 €", "50–100 €", "100–150 €"],
        horizontal=True,
    )

st.markdown("---")

st.subheader("2. Πληροφορίες στέγης & προσανατολισμός")

orientation_answer = None
if mounting == "Κεραμοσκεπή":
    orientation_answer = st.radio(
        "Ο προσανατολισμός της σκεπής είναι περίπου νότιος;",
        ["Ναι, είναι περίπου νότιος/καλός", "Όχι, δεν είναι ιδανικός"],
    )
else:
    orientation_answer = "Ναι, είναι περίπου νότιος/καλός"

bad_orientation = orientation_answer == "Όχι, δεν είναι ιδανικός"

shading = st.radio(
    "Υπάρχει σκίαση στον ηλιακό κατά τη διάρκεια της ημέρας (δέντρα, διπλανά κτίρια κ.λπ.);",
    ["Όχι", "Ναι"],
    horizontal=True,
)

st.markdown("---")

st.subheader("3. Τύπος σύνδεσης & εγκατάστασης")

connection_choice = st.radio(
    "Θέλουμε ο ηλιακός να συνδεθεί με λέβητα ή αντλία θερμότητας (3πλής ενέργειας);",
    ["Όχι, μόνο ηλιακός", "Ναι, με λέβητα", "Ναι, με αντλία θερμότητας"],
)
st.caption("Δεν προτείνεται σύνδεση 3πλής ενέργειας εκτός από ελάχιστες περιπτώσεις – θα το αξιολογήσουμε μαζί σας.")

if connection_choice == "Όχι, μόνο ηλιακός":
    triple_mode = "none"
elif connection_choice == "Ναι, με λέβητα":
    triple_mode = "boiler"
else:
    triple_mode = "hp"

need_crane = st.radio(
    "Θα απαιτηθεί χρήση γερανού για την εγκατάσταση;",
    ["Όχι", "Ναι"],
    horizontal=True,
)

install_interest = st.radio(
    "Σας ενδιαφέρει η εγκατάσταση ή μόνο η αγορά του προϊόντος;",
    ["Μόνο αγορά προϊόντος", "Προϊόν + εγκατάσταση"],
)

wants_install = install_interest == "Προϊόν + εγκατάσταση"

replace_old = "Όχι"
floor_install = ""
has_hot_cold_stubs = None
has_boiler_lines = None

if wants_install:
    st.markdown("##### Πληροφορίες για την εγκατάσταση")
    replace_old = st.radio(
        "Υπάρχει ήδη ηλιακός που θα χρειαστεί αντικατάσταση/αποξήλωση;",
        ["Όχι", "Ναι"],
        horizontal=True,
    )
    floor_install = st.text_input("Σε ποιον όροφο θα γίνει η εγκατάσταση; (π.χ. 3ος, δώμα)", value="")
    has_hot_cold_stubs = st.radio(
        "Αν δεν υπάρχει ήδη ηλιακός, υπάρχουν οι αναμονές ζεστού/κρύου πάνω στην ταράτσα/στέγη;",
        ["Ναι", "Όχι"],
        horizontal=True,
    )
    if triple_mode in ("boiler", "hp"):
        has_boiler_lines = st.radio(
            "Για ηλιακό τριπλής ενέργειας, υπάρχουν ήδη οι γραμμές του λέβητα/αντλίας μέχρι τον ηλιακό;",
            ["Ναι", "Όχι"],
            horizontal=True,
        )

st.markdown("---")

st.subheader("4. Στοιχεία επικοινωνίας (προαιρετικά)")

col1, col2 = st.columns(2)
with col1:
    name = st.text_input("Ονοματεπώνυμο", value="")
    phone = st.text_input("Τηλέφωνο", value="")
with col2:
    email = st.text_input("Email", value="")
    address = st.text_input("Διεύθυνση ακινήτου (πόλη / περιοχή)", value="")

submitted = st.button("✅ Υπολογισμός πρότασης ηλιακού", type="primary")

# =========================
# ΥΠΟΛΟΓΙΣΜΟΙ ΜΕΤΑ ΤΗΝ ΥΠΟΒΟΛΗ
# =========================
if submitted:
    st.markdown("---")
    base_capacity = pick_capacity_from_people(people)

    # Επιλογή μοντέλων
    delta_model = pick_delta_model(base_capacity, triple_mode, bad_orientation)
    calpak_model = pick_calpak_model(people)

    # Τιμές προϊόντων με/χωρίς πρόγραμμα (-5% έκπτωση)
    delta_price_product = apply_program_discount(delta_model.price, has_program)
    calpak_price_product = apply_program_discount(calpak_model.price, has_program)

    # +40€ για κεραμοσκεπή στη Delta
    if mounting == "Κεραμοσκεπή":
        delta_price_product += 40.0

    # Κόστος εγκατάστασης
    install_cost = calc_install_cost(
        mounting=mounting,
        wants_install=wants_install,
        replace_old=replace_old,
        need_crane=need_crane,
        has_hot_cold_stubs=has_hot_cold_stubs,
    )

    # Σύνολο πακέτου
    delta_total = delta_price_product + (install_cost if wants_install else 0.0)
    calpak_total = calpak_price_product + (install_cost if wants_install else 0.0)

    # Ίδια συμμετοχή με επιδότηση (αν υπάρχει)
    def customer_share(total: float) -> float:
        return total * (1 - subsidy_rate)

    delta_customer = customer_share(delta_total)
    calpak_customer = customer_share(calpak_total)

    # Δόσεις με 13% για 36 μήνες
    delta_monthly = calc_monthly_payment(delta_customer, annual_rate=0.13, months=36) if wants_installments == "Ναι" else 0.0
    calpak_monthly = calc_monthly_payment(calpak_customer, annual_rate=0.13, months=36) if wants_installments == "Ναι" else 0.0

    # =========================
    # ΕΜΦΑΝΙΣΗ ΠΡΟΤΑΣΕΩΝ
    # =========================

    st.subheader("📊 Προτεινόμενη χωρητικότητα")
    st.write(f"Με βάση τα **{people} άτομα**, η βασική προτεινόμενη χωρητικότητα είναι περίπου **{base_capacity} lt**.")

    # --- Delta Solar ---
    st.markdown("## 🔹 Πρόταση Οικονομικής Σειράς – Delta Solar")

    st.write(
        f"**Μοντέλο:** Delta Solar {delta_model.capacity} lt, συλλέκτης {delta_model.area:.2f} m², "
        f"{delta_model.type if delta_model.type else '2πλής ενέργειας'}"
    )
    if mounting == "Κεραμοσκεπή":
        st.caption("Η κεραμοσκεπή προσθέτει +40€ λόγω βάσεων/κιτ στήριξης (μόνο για Delta Solar).")
    if bad_orientation:
        st.caption("Επιλέχθηκε μεγαλύτερη επιφάνεια συλλέκτη λόγω μη ιδανικού προσανατολισμού/κλίσης.")
    if shading == "Ναι":
        st.caption("Υπάρχει σκίαση – θα το λάβουμε υπόψη μας στην τελική πρόταση.")

    st.write(f"**Τιμή προϊόντος (με ΦΠΑ):** ~**{delta_price_product:,.0f} €**")

    if wants_install:
        st.write(f"**Ενδεικτικό κόστος εργασιών & υλικών εγκατάστασης:** ~**{install_cost:,.0f} €**")
        st.write(f"**Συνολικό ενδεικτικό κόστος πακέτου (προϊόν + εγκατάσταση):** ~**{delta_total:,.0f} €**")
    else:
        st.write("**Δεν έχει υπολογιστεί εγκατάσταση, αφορά μόνο αγορά προϊόντος.**")

    if has_program:
        st.write(f"**Εκτιμώμενη ίδια συμμετοχή με επιδότηση {int(subsidy_rate*100)}%:** ~**{delta_customer:,.0f} €**")
    else:
        st.write("**Δεν υπάρχει πρόγραμμα – έχει εφαρμοστεί έκπτωση 5% στην τιμή του προϊόντος.**")
        st.write(f"**Ενδεικτικό ποσό πληρωμής (χωρίς επιδότηση):** ~**{delta_customer:,.0f} €**")

    if wants_installments == "Ναι" and delta_monthly > 0:
        st.write(
            f"**Ενδεικτική μηνιαία δόση (36 μήνες, 13% σταθερό επιτόκιο):** "
            f"~**{delta_monthly:,.0f} € / μήνα**"
        )

    # --- Calpak ---
    st.markdown("---")
    st.markdown("## 🔹 Εναλλακτική Πρόταση – Calpak")

    st.write(
        f"**Μοντέλο:** Calpak {calpak_model.capacity} lt, συλλέκτης {calpak_model.area:.2f} m² "
        "(σειρά 2πλής ενέργειας)"
    )
    st.caption("Στην Calpak δεν υπάρχει επιβάρυνση για κεραμοσκεπή.")

    st.write(f"**Τιμή προϊόντος (με ΦΠΑ):** ~**{calpak_price_product:,.0f} €**")

    if wants_install:
        st.write(f"**Ενδεικτικό κόστος εργασιών & υλικών εγκατάστασης:** ~**{install_cost:,.0f} €**")
        st.write(f"**Συνολικό ενδεικτικό κόστος πακέτου (προϊόν + εγκατάσταση):** ~**{calpak_total:,.0f} €**")
    else:
        st.write("**Δεν έχει υπολογιστεί εγκατάσταση, αφορά μόνο αγορά προϊόντος.**")

    if has_program:
        st.write(f"**Εκτιμώμενη ίδια συμμετοχή με επιδότηση {int(subsidy_rate*100)}%:** ~**{calpak_customer:,.0f} €**")
    else:
        st.write("**Δεν υπάρχει πρόγραμμα – έχει εφαρμοστεί έκπτωση 5% στην τιμή του προϊόντος.**")
        st.write(f"**Ενδεικτικό ποσό πληρωμής (χωρίς επιδότηση):** ~**{calpak_customer:,.0f} €**")

    if wants_installments == "Ναι" and calpak_monthly > 0:
        st.write(
            f"**Ενδεικτική μηνιαία δόση (36 μήνες, 13% σταθερό επιτόκιο):** "
            f"~**{calpak_monthly:,.0f} € / μήνα**"
        )

    st.markdown("---")
    st.subheader("⚠ Σημαντικές παρατηρήσεις")

    if replace_old == "Ναι":
        st.write("- Θα γίνει αποξήλωση του παλιού ηλιακού. **Δεν παρέχεται ανακύκλωση της παλιάς συσκευής.**")

    if triple_mode in ("boiler", "hp"):
        st.write(
            "- Η επιλογή ηλιακού τριπλής ενέργειας (σύνδεση με λέβητα ή αντλία θερμότητας) "
            "δεν προτείνεται γενικά, εκτός από ελάχιστες, ειδικές περιπτώσεις."
        )
        if has_boiler_lines == "Όχι":
            st.write("- Για τριπλής ενέργειας ΔΕΝ υπάρχουν γραμμές λέβητα/ΑΘ – πιθανόν να χρειαστούν πρόσθετες εργασίες.")

    st.write(
        "Η παραπάνω κοστολόγηση αποτελεί **προϊόν προκοστολόγησης**. "
        "Για να καθοριστεί το τελικό κόστος απαιτείται αυτοψία στον χώρο, "
        "έλεγχος των σωληνώσεων, της στέγης/ταράτσας και των συνθηκών εγκατάστασης."
    )

else:
    st.info("Συμπλήρωσε τα στοιχεία και πάτησε «Υπολογισμός πρότασης ηλιακού».")

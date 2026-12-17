const menuToggle = document.getElementById("menuToggle");
const sidebar = document.getElementById("sidebar");

if (menuToggle && sidebar) {

    // Open / close sidebar using hamburger button
    menuToggle.addEventListener("click", function () {
        sidebar.classList.toggle("active");
    });

    // Close sidebar when clicking a navigation link
    const navLinks = sidebar.querySelectorAll(".nav-link");

    navLinks.forEach(function (link) {
        link.addEventListener("click", function () {
            sidebar.classList.remove("active");
        });
    });

    // Close sidebar when clicking Logout
    const logoutLink = sidebar.querySelector(".logout-link");

    if (logoutLink) {
        logoutLink.addEventListener("click", function () {
            sidebar.classList.remove("active");
        });
    }

    // Close sidebar when clicking outside it
    document.addEventListener("click", function (event) {

        const clickedInsideSidebar = sidebar.contains(event.target);
        const clickedMenuButton = menuToggle.contains(event.target);

        if (
            sidebar.classList.contains("active") &&
            !clickedInsideSidebar &&
            !clickedMenuButton
        ) {
            sidebar.classList.remove("active");
        }
    });
}



document.addEventListener('DOMContentLoaded', function () {
    const container = document.getElementById('sale-items');
    const addButton = document.getElementById('add-sale-item');
    const template = document.getElementById('empty-sale-item');
    const totalForms = document.getElementById('id_items-TOTAL_FORMS');

    if (!container || !addButton || !template || !totalForms) {
        return;
    }

    addButton.addEventListener('click', function () {
        const index = Number(totalForms.value);
        const html = template.innerHTML.replace(
            /__prefix__/g,
            index
        );

        container.insertAdjacentHTML('beforeend', html);
        totalForms.value = index + 1;
    });

    container.addEventListener('click', function (event) {
        const button = event.target.closest('.remove-sale-item');

        if (!button) {
            return;
        }

        const rows = container.querySelectorAll('.sale-item-row');

        if (rows.length <= 1) {
            alert('At least one product row must remain.');
            return;
        }

        button.closest('.sale-item-row').remove();
        // Do not decrement TOTAL_FORMS: Django uses the submitted
        // indexes to identify the remaining form rows.
    });
});



document.addEventListener('DOMContentLoaded', function () {

    const container = document.getElementById(
        'delivery-items-container'
    );

    const addButton = document.getElementById(
        'add-delivery-item'
    );

    const emptyFormContainer = document.getElementById(
        'delivery-empty-form'
    );

    const totalForms = document.getElementById(
        'id_items-TOTAL_FORMS'
    );

    const locationSelect = document.getElementById('id_location');

    // Only run this functionality on the Delivery Note form.
    if (
        !container ||
        !addButton ||
        !emptyFormContainer ||
        !totalForms ||
        !locationSelect
    ) {
        return;
    }

    let availableProducts = [];

    function updateProductDropdowns() {
        const productSelects = container.querySelectorAll(
            'select[name$="-product"]'
        );

        productSelects.forEach(select => {
            const selectedValue = select.value;

            select.innerHTML = '';
            select.add(new Option('---------', ''));

            availableProducts.forEach(product => {
                const label = product.sku
                    ? `${product.name} (${product.sku}) - ${product.quantity} available`
                    : `${product.name} - ${product.quantity} available`;

                select.add(new Option(label, product.id));
            });

            if (availableProducts.some(
                product => String(product.id) === selectedValue
            )) {
                select.value = selectedValue;
            }
        });
    }

    
    function loadProductsForLocation() {
        const locationId = locationSelect.value;

        // Preserve existing product selections before clearing dropdowns.
        const savedSelections = Array.from(
            container.querySelectorAll('select[name$="-product"]')
        ).map(select => ({
            select: select,
            value: select.value
        }));

        availableProducts = [];
        updateProductDropdowns();

        if (!locationId) {
            return;
        }

        fetch(`/delivery-notes/products-for-location/${locationId}/`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Could not load products.');
                }

                return response.json();
            })
            .then(products => {
                availableProducts = products;

                updateProductDropdowns();

                // Restore previously selected products.
                savedSelections.forEach(item => {
                    const productExists = availableProducts.some(
                        product => String(product.id) === item.value
                    );

                    if (productExists) {
                        item.select.value = item.value;
                    }
                });
            })
            .catch(error => {
                console.error(error);
            });
    }

    locationSelect.addEventListener(
        'change',
        loadProductsForLocation
    );

    // Load products for the initially selected location.
    loadProductsForLocation();

    addButton.addEventListener('click', function () {

        const formIndex = parseInt(totalForms.value);

        let emptyForm = emptyFormContainer.innerHTML;

        emptyForm = emptyForm.replace(
            /__prefix__/g,
            formIndex
        );

        const temporaryContainer = document.createElement('tbody');

        temporaryContainer.innerHTML = emptyForm;

        const newRow = temporaryContainer.querySelector(
            '.delivery-item-row'
        );

        container.appendChild(newRow);

        // Apply the selected location's product list to the new row.
        updateProductDropdowns();

        totalForms.value = formIndex + 1;

    });

    container.addEventListener('change', function (event) {

        if (
            event.target.matches('input[type="checkbox"]') &&
            event.target.name.endsWith('-DELETE')
        ) {

            const row = event.target.closest(
                '.delivery-item-row'
            );

            row.style.display = event.target.checked
                ? 'none'
                : '';

        }

    });

});


document.addEventListener('DOMContentLoaded', function () {
    const customerSelect = document.getElementById('id_customer');
    const invoiceSelect = document.getElementById('id_invoice');
    const locationSelect = document.getElementById('id_location');
    const deliveryItemsSection = document.getElementById(
        'delivery-items-section'
    );

    if (
        !customerSelect ||
        !invoiceSelect ||
        !locationSelect ||
        !deliveryItemsSection
    ) {
        return;
    }

    // Keep a copy of the original location options.
    const originalLocationOptions = Array.from(
        locationSelect.options
    ).map(option => option.cloneNode(true));

    let customerInvoices = [];

    function restoreLocations() {
        locationSelect.replaceChildren(
            ...originalLocationOptions.map(option => option.cloneNode(true))
        );
    }

    function updateInvoiceSelection() {
        const selectedInvoice = customerInvoices.find(
            invoice => String(invoice.id) === invoiceSelect.value
        );

        if (selectedInvoice) {
            // Restrict location to the invoice's location.
            locationSelect.replaceChildren(
                new Option('---------', ''),
                new Option(
                    selectedInvoice.location_name,
                    selectedInvoice.location_id
                )
            );

            locationSelect.value = selectedInvoice.location_id;
            locationSelect.dispatchEvent(new Event('change'));

            // Invoice items will be used, so hide manual product entry.
            deliveryItemsSection.style.display = 'none';

        } else {
            // No invoice selected: restore all available locations.
            restoreLocations();

            deliveryItemsSection.style.display = '';
        }
    }

    function loadCustomerInvoices() {
        const customerId = customerSelect.value;

        invoiceSelect.innerHTML = '';
        invoiceSelect.add(new Option('---------', ''));

        customerInvoices = [];

        // Reset location and show manual delivery items.
        restoreLocations();
        locationSelect.value = '';
        deliveryItemsSection.style.display = '';
        locationSelect.dispatchEvent(new Event('change'));

        if (!customerId) {
            return;
        }

        fetch(`/delivery-notes/invoices-for-customer/${customerId}/`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Could not load invoices.');
                }

                return response.json();
            })
            .then(invoices => {
                customerInvoices = invoices;

                if (invoices.length === 0) {
                    invoiceSelect.add(
                        new Option(
                            'No issued invoices for this customer',
                            ''
                        )
                    );
                    return;
                }

                invoices.forEach(invoice => {
                    invoiceSelect.add(
                        new Option(
                            invoice.invoice_number,
                            invoice.id
                        )
                    );
                });
            })
            .catch(error => {
                console.error(error);

                invoiceSelect.add(
                    new Option('Unable to load invoices', '')
                );
            });
    }

    customerSelect.addEventListener(
        'change',
        loadCustomerInvoices
    );

    invoiceSelect.addEventListener(
        'change',
        updateInvoiceSelection
    );

    // Initialise the form.
    loadCustomerInvoices();
});



document.addEventListener('DOMContentLoaded', function () {

    const messages = document.querySelectorAll(
        '.messages-container .alert'
    );

    messages.forEach(function (message) {

        setTimeout(function () {

            message.classList.add('fade-out');

            setTimeout(function () {
                message.remove();
            }, 400);

        }, 5000);

    });

});


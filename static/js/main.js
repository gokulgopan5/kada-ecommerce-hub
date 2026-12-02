
document.addEventListener('DOMContentLoaded', function () {

    const variantData = document.querySelectorAll('.variant-data');
    const colourButtons = document.querySelectorAll('.colour-option');

    const mainImage = document.getElementById('main-product-image');
    const thumbnailList = document.getElementById('thumbnail-list');

    const selectedColour = document.getElementById('selected-colour');
    const variantStock = document.getElementById('variant-stock');

    const sizeOptions = document.getElementById('size-options');
    const selectedSize = document.getElementById('selected-size');

    const addToBagButton = document.getElementById('add-to-bag-button');
    const selectedVariantInput = document.getElementById('selected-variant-id');
    const selectedSizeInput = document.getElementById('selected-size-value');

    const categoryElement = document.getElementById('product-category');

    const categoryName = categoryElement
        ? categoryElement.dataset.category.trim().toLowerCase()
        : '';

    const requiresSize = categoryName === 'apparel';

    if (!mainImage || !thumbnailList) return;

    let currentVariant = null;
    let currentSize = null;

    // INITIAL DISPLAY
    if (sizeOptions && selectedSize) {
        if (requiresSize) {
            sizeOptions.style.display = 'flex';
            selectedSize.style.display = 'block';
        } else {
            sizeOptions.style.display = 'none';
            selectedSize.style.display = 'none';
        }
    }

    // UPDATE BUTTON STATE
    function updateButtonState() {
        if (!currentVariant) {
            addToBagButton.disabled = true;
            return;
        }

        const stock = requiresSize
            ? Number(
                Array.from(currentVariant.querySelectorAll('.size-data'))
                    .find(size => size.dataset.size === currentSize)
                    ?.dataset.stock || 0
            )
            : Number(currentVariant.dataset.stock);

        const validSelection = requiresSize
            ? Boolean(currentSize) && stock > 0
            : stock > 0;

        addToBagButton.disabled = !validSelection;
    }

    // SELECT SIZE
    function selectSize(sizeButton) {
        const stock = Number(sizeButton.dataset.stock);

        if (stock <= 0) return;

        currentSize = sizeButton.dataset.size;

        document.querySelectorAll('.size-option').forEach(button => {
            button.classList.remove('active');
        });

        sizeButton.classList.add('active');

        selectedSize.textContent = `Selected size: ${currentSize}`;
        selectedSizeInput.value = currentSize;

        variantStock.textContent = `${stock} pieces available`;

        updateButtonState();
    }

    // DISPLAY SIZES
    function displaySizes(variant) {

        sizeOptions.innerHTML = '';

        currentSize = null;
        selectedSize.textContent = 'Choose your size';
        selectedSizeInput.value = '';

        variantStock.textContent = 'Select a size to see availability.';

        addToBagButton.disabled = true;

        const sizes = Array.from(
            variant.querySelectorAll('.size-data')
        );

        if (sizes.length === 0) {
            sizeOptions.innerHTML =
                '<p class="size-placeholder">Sizes are not available yet.</p>';

            variantStock.textContent = 'Sizes are not available.';
            return;
        }

        sizes.forEach(size => {

            const sizeButton = document.createElement('button');

            const stock = Number(size.dataset.stock);

            sizeButton.type = 'button';
            sizeButton.className = 'size-option';
            sizeButton.textContent = size.dataset.size;

            sizeButton.dataset.size = size.dataset.size;
            sizeButton.dataset.stock = stock;

            if (stock <= 0) {
                sizeButton.classList.add('out-of-stock');
                sizeButton.disabled = true;
                sizeButton.title = 'Out of stock';
            }

            sizeButton.addEventListener('click', function () {
                selectSize(sizeButton);
            });

            sizeOptions.appendChild(sizeButton);
        });

        if (sizes.every(size => Number(size.dataset.stock) <= 0)) {
            variantStock.textContent = 'Currently out of stock';
        }
    }

    // SELECT COLOUR / VARIANT
    function selectVariant(variantId) {

        const variant = Array.from(variantData).find(
            item => item.dataset.id === variantId
        );

        if (!variant) return;

        currentVariant = variant;
        currentSize = null;

        selectedVariantInput.value = variantId;
        selectedSizeInput.value = '';

        if (selectedColour) {
            selectedColour.textContent = variant.dataset.name;
        }

        colourButtons.forEach(button => {
            button.classList.toggle(
                'active',
                button.dataset.variant === variantId
            );
        });

        if (requiresSize) {

            displaySizes(variant);

        } else {

            sizeOptions.style.display = 'none';
            selectedSize.style.display = 'none';

            const stock = Number(variant.dataset.stock);

            variantStock.textContent = stock > 0
                ? `${stock} pieces available`
                : 'Currently out of stock';

            updateButtonState();
        }

        // UPDATE PRODUCT IMAGES
        const images = Array.from(
            variant.querySelectorAll('.image-data')
        );

        thumbnailList.innerHTML = '';

        const primaryImage = images.find(
            image => image.dataset.primary === 'true'
        );

        const firstImage = primaryImage || images[0];

        if (firstImage) {
            mainImage.src = firstImage.dataset.url;
        } else {
            mainImage.removeAttribute('src');
        }

        images.forEach((image, index) => {

            const thumbnail = document.createElement('img');

            thumbnail.src = image.dataset.url;

            thumbnail.alt =
                `${variant.dataset.name} - Image ${index + 1}`;

            thumbnail.className = 'product-thumbnail';

            if (image === firstImage) {
                thumbnail.classList.add('selected-thumbnail');
            }

            thumbnail.addEventListener('click', function () {

                mainImage.src = image.dataset.url;

                document.querySelectorAll('.product-thumbnail').forEach(item => {
                    item.classList.remove('selected-thumbnail');
                });

                thumbnail.classList.add('selected-thumbnail');
            });

            thumbnailList.appendChild(thumbnail);
        });
    }

    // COLOUR BUTTON EVENTS
    colourButtons.forEach(button => {

        button.addEventListener('click', function () {
            selectVariant(button.dataset.variant);
        });

    });

    // SELECT FIRST COLOUR AUTOMATICALLY
    if (colourButtons.length > 0) {
        selectVariant(colourButtons[0].dataset.variant);
    }

});

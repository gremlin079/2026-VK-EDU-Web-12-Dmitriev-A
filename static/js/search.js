document.addEventListener('DOMContentLoaded', function () {

    const input = document.getElementById(
        'question-search-input'
    );

    const form = document.getElementById(
        'header-search-form'
    );

    const suggestionsBox = document.getElementById(
        'search-suggestions'
    );

    if (!input || !form || !suggestionsBox) {
        return;
    }

    const suggestionsUrl = '/search/suggestions/';

    let debounceTimer = null;

    let activeController = null;

    let lastResults = [];


    function hideSuggestions() {

        suggestionsBox.hidden = true;

        input.setAttribute(
            'aria-expanded',
            'false'
        );
    }


    function renderSuggestions(results) {

        suggestionsBox.replaceChildren();

        lastResults = results;

        if (results.length === 0) {

            const emptyElement = document.createElement('div');

            emptyElement.className = 'search-suggestions-empty';

            emptyElement.textContent = 'Ничего не найдено';

            suggestionsBox.appendChild(emptyElement);

            suggestionsBox.hidden = false;

            input.setAttribute('aria-expanded', 'true');

            return;
        }

        results.forEach(function (result) {

            const link = document.createElement('a');

            link.className = 'search-suggestion';

            link.href = result.url;

            link.setAttribute('role', 'option');

            const title = document.createElement('span');

            title.className = 'search-suggestion-title';

            title.textContent = result.title;

            const preview = document.createElement('span');

            preview.className = 'search-suggestion-preview';

            preview.textContent = result.preview;

            link.appendChild(title);

            link.appendChild(preview);

            suggestionsBox.appendChild(link);

        });

        suggestionsBox.hidden = false;

        input.setAttribute('aria-expanded', 'true');
    }



    async function fetchSuggestions() {

        const searchText = input.value.trim();

        if (searchText.length < 2) {

            lastResults = [];

            hideSuggestions();

            return;
        }

        if (activeController) {

            activeController.abort();

        }

        activeController = new AbortController();

        const params = new URLSearchParams({
            q: searchText
        });

        try {

            const response = await fetch(
                `${suggestionsUrl}?${params.toString()}`,
                {
                    method: 'GET',

                    credentials: 'same-origin',

                    headers: {
                        'X-Requested-With': 'XMLHttpRequest'
                    },

                    signal: activeController.signal
                }
            );

            if (!response.ok) {

                throw new Error(
                    `Ошибка поиска: ${response.status}`
                );

            }

            const data = await response.json();

            if (input.value.trim() !== searchText) {
                return;
            }

            renderSuggestions(data.results || []);

        } catch (error) {

            if (error.name !== 'AbortError') {

                console.error(
                    'Ошибка получения поисковых подсказок:',
                    error
                );

                hideSuggestions();

            }

        }

    }


    input.addEventListener('input', function () {

        clearTimeout(debounceTimer);

        if (input.value.trim().length < 2) {

            if (activeController) {
                activeController.abort();
            }

            lastResults = [];

            hideSuggestions();

            return;
        }

        debounceTimer = setTimeout(
            fetchSuggestions,
            300
        );

    });


    input.addEventListener('keydown', function (event) {

        if (event.key === 'Escape') {

            hideSuggestions();

        }

        if (event.key === 'ArrowDown') {

            const firstSuggestion = suggestionsBox.querySelector(
                '.search-suggestion'
            );

            if (firstSuggestion) {

                event.preventDefault();

                firstSuggestion.focus();

            }

        }

    });


    form.addEventListener('submit', function (event) {

        if (input.value.trim().length < 2) {

            event.preventDefault();

            hideSuggestions();

        }

    });

    document.addEventListener('click', function (event) {

        if (!form.contains(event.target)) {

            hideSuggestions();

        }

    });

    input.addEventListener('focus', function () {

        if (lastResults.length > 0) {

            suggestionsBox.hidden = false;

            input.setAttribute('aria-expanded', 'true');

        }

    });

});
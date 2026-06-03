document.addEventListener('DOMContentLoaded', function() {
    setTimeout(function() {
        document.querySelectorAll('.alert').forEach(function(el) {
            el.style.transition = 'opacity .5s';
            el.style.opacity = '0';
            setTimeout(function() { el.remove(); }, 500);
        });
    }, 4000);

    document.querySelectorAll('.table-search').forEach(function(input) {
        var table = input.closest('.card').querySelector('.table');
        if (table) {
            input.addEventListener('input', function() {
                filterTable(this.value, table);
            });
        }
    });

    document.querySelectorAll('.table thead th').forEach(function(th, index) {
        if (th.classList.contains('no-sort') || th.closest('.actions')) {
            return;
        }
        th.style.cursor = 'pointer';
        th.title = 'Click to sort';
        th.addEventListener('click', function() {
            var table = this.closest('.table');
            var ascending = !this.classList.contains('sort-asc');
            table.querySelectorAll('thead th').forEach(function(h) {
                h.classList.remove('sort-asc', 'sort-desc');
            });
            this.classList.add(ascending ? 'sort-asc' : 'sort-desc');
            sortTable(table, index, ascending);
        });
    });

    document.querySelectorAll('.table-toolbar').forEach(function(toolbar) {
        if (toolbar.querySelector('.export-dropdown')) return;
        var table = toolbar.closest('.card').querySelector('.table');
        if (!table) return;
        var actions = document.createElement('div');
        actions.className = 'table-toolbar-actions';
        actions.innerHTML =
            '<div class="export-dropdown">' +
            '<button class="btn btn-sm btn-outline" onclick="this.nextElementSibling.classList.toggle(\'show\')">Export &#9660;</button>' +
            '<div class="export-menu">' +
            '<a onclick="exportTable(this, \'csv\')">CSV</a>' +
            '<a onclick="exportTable(this, \'xls\')">Excel</a>' +
            '<a onclick="exportTable(this, \'pdf\')">PDF</a>' +
            '</div>' +
            '</div>';
        toolbar.appendChild(actions);
    });

    document.addEventListener('click', function(e) {
        if (!e.target.closest('.export-dropdown')) {
            document.querySelectorAll('.export-menu.show').forEach(function(m) {
                m.classList.remove('show');
            });
        }
    });
});

function filterTable(value, table) {
    var searchTerm = value.toLowerCase();
    var rows = table.querySelectorAll('tbody tr');
    rows.forEach(function(row) {
        if (row.querySelector('td[colspan]')) return;
        var text = row.textContent.toLowerCase();
        row.style.display = text.includes(searchTerm) ? '' : 'none';
    });
}

function sortTable(table, colIndex, ascending) {
    var tbody = table.querySelector('tbody');
    var rows = Array.from(tbody.querySelectorAll('tr'));
    var noDataRow = rows.filter(function(r) { return r.querySelector('td[colspan]'); });
    var dataRows = rows.filter(function(r) { return !r.querySelector('td[colspan]'); });
    dataRows.sort(function(a, b) {
        var aText = a.cells[colIndex] ? a.cells[colIndex].textContent.trim() : '';
        var bText = b.cells[colIndex] ? b.cells[colIndex].textContent.trim() : '';
        var aClean = aText.replace(/[^0-9.\-]/g, '');
        var bClean = bText.replace(/[^0-9.\-]/g, '');
        var aNum = parseFloat(aClean);
        var bNum = parseFloat(bClean);
        if (!isNaN(aNum) && !isNaN(bNum)) {
            return ascending ? aNum - bNum : bNum - aNum;
        }
        return ascending ? aText.localeCompare(bText) : bText.localeCompare(aText);
    });
    dataRows.forEach(function(row) { tbody.appendChild(row); });
    noDataRow.forEach(function(row) { tbody.appendChild(row); });
}

function exportTable(el, format) {
    var toolbar = el.closest('.table-toolbar');
    var table = toolbar.closest('.card').querySelector('.table');
    if (!table) return;
    el.closest('.export-menu').classList.remove('show');

    var filename = document.title.replace(/[^a-zA-Z0-9]/g, '_') || 'export';

    if (format === 'csv') exportCSV(table, filename);
    else if (format === 'xls') exportXLS(table, filename);
    else if (format === 'pdf') exportPDF(table, filename);
}

function getTableData(table) {
    var data = [];
    var headers = [];
    var headerRow = table.querySelector('thead tr');
    if (headerRow) {
        headerRow.querySelectorAll('th, td').forEach(function(th) {
            headers.push(th.textContent.trim());
        });
    }
    data.push(headers);
    table.querySelectorAll('tbody tr').forEach(function(row) {
        if (row.querySelector('td[colspan]')) return;
        if (row.style.display === 'none') return;
        var rowData = [];
        row.querySelectorAll('td').forEach(function(td) {
            rowData.push(td.textContent.trim());
        });
        if (rowData.length) data.push(rowData);
    });
    return data;
}

function exportCSV(table, filename) {
    var data = getTableData(table);
    var csv = data.map(function(row) {
        return row.map(function(cell) {
            var s = String(cell).replace(/"/g, '""');
            return (s.includes(',') || s.includes('"') || s.includes('\n')) ? '"' + s + '"' : s;
        }).join(',');
    }).join('\n');
    var bom = '\uFEFF';
    var blob = new Blob([bom + csv], { type: 'text/csv;charset=utf-8;' });
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename + '.csv';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
}

function exportXLS(table, filename) {
    var html = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">' +
        '<head><meta charset="utf-8"><!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet><x:Name>Data</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet></x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]-->' +
        '</head><body>' + table.outerHTML + '</body></html>';
    var blob = new Blob([html], { type: 'application/vnd.ms-excel' });
    var link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename + '.xls';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
}

function exportPDF(table, filename) {
    var clone = table.cloneNode(true);
    clone.querySelectorAll('.actions, .no-sort').forEach(function(el) {
        var cells = el.closest('th, td');
        if (cells) cells.remove();
    });
    clone.querySelectorAll('th:last-child, td:last-child').forEach(function(cell) {
        if (cell.querySelector('a.btn')) cell.remove();
    });
    var win = window.open('', '_blank');
    win.document.write('<!DOCTYPE html><html><head><meta charset="utf-8"><title>' + filename + '</title>');
    win.document.write('<style>' +
        'body { font-family: -apple-system, sans-serif; padding: 20px; }' +
        'table { border-collapse: collapse; width: 100%; font-size: 12px; }' +
        'th, td { border: 1px solid #ccc; padding: 6px 8px; text-align: left; }' +
        'th { background: #f0f0f0; font-weight: 600; }' +
        'tr:nth-child(even) td { background: #fafafa; }' +
        '@media print { body { padding: 0; } }' +
        '</style></head><body>');
    win.document.write('<h2>' + document.title + '</h2>');
    win.document.write(clone.outerHTML);
    win.document.write('</body></html>');
    win.document.close();
    setTimeout(function() { win.focus(); win.print(); }, 500);
}

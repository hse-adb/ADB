<%inherit file="app.mako"/>

<%block name="footer">
    <div class="row-fluid" style="padding-top: 15px; border-top: 1px solid black;">
        <div class="span12" style="text-align: center;">
            <% license_icon = h.format_license_icon_url(request) %>
            % if license_icon:
            <a rel="license" href="${request.dataset.license}">
                <img alt="License" style="border-width:0" src="${license_icon}" />
            </a>
            <br />
            % endif
            ${request.dataset.formatted_name()} edited by
            <span xmlns:cc="https://creativecommons.org/ns#"
                  property="cc:attributionName"
                  rel="cc:attributionURL">
                ${request.dataset.formatted_editors()}
            </span>
            <br />
            is licensed under a
            <a rel="license" href="${request.dataset.license}">
                ${request.dataset.jsondata.get('license_name', request.dataset.license)}</a>.
        </div>
    </div>
</%block>

${next.body()}

<script>
$(function () {
  function syncTopInfo(api) {
    var $wrapper = $(api.table().container());
    var $bottomInfo = $wrapper.find('div.dataTables_info').last();
    if (!$bottomInfo.length) {
      return;
    }
    var $topInfo = $wrapper.find('div.dataTables_info.top-info');
    if (!$topInfo.length) {
      $topInfo = $('<div class="dataTables_info top-info"></div>');
      var $filter = $wrapper.find('div.dataTables_filter').first();
      if ($filter.length) {
        $filter.before($topInfo);
      } else {
        $wrapper.prepend($topInfo);
      }
    }
    $topInfo.text($bottomInfo.text());
  }

  $(document).on('init.dt draw.dt', function (e, settings) {
    if (settings && settings.oInstance && settings.oInstance.api) {
      syncTopInfo(settings.oInstance.api());
    } else if (settings) {
      syncTopInfo(new $.fn.dataTable.Api(settings));
    }
  });

  $('table.js-table-search-sort').each(function () {
    if ($.fn.DataTable && !$.fn.DataTable.isDataTable(this)) {
      $(this).DataTable({
        paging: true,
        searching: true,
        ordering: true,
        autoWidth: false
      });
    }
  });
});
</script>

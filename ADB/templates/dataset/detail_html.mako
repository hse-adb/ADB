<%inherit file="../home_comp.mako"/>

<%block name="head">
    <style>
        #contextnavbar {
            display: none;
        }
    </style>
</%block>

<h2>Акциональная база данных</h2>

<p class="lead">
    Эта база данных была создана студентами ОП "Фундаментальная и компьютерная лингвистика" НИУ ВШЭ
</p>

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

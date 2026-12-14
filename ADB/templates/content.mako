<%inherit file="ADB.mako"/>

<%block name="head">
    <style>
        #contextnavbar {
            display: none;
        }
        .intro-section-heading {
            font-size: calc(38.5px / 2);
            line-height: 1.4;
        }
    </style>
</%block>

${next.body()}

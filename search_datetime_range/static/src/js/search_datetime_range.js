odoo.define('quick_search_datetime_range.listview', function (require) {
    "use strict";

    var time = require('web.time');
    var core = require('web.core');
    var data = require('web.data');
    var session = require('web.session');
    var utils = require('web.utils');
    var _t = core._t;
    var _lt = core._lt;
    var QWeb = core.qweb;
    var config = require('web.config');

    function is_mobile() {
        return config.device.size_class <= config.device.SIZES.XS;
    }

    var ListController = require('web.ListController');
    var KanbanController = require('web.KanbanController');
    var PivotController = require('web.PivotController');

    var SearchTimeRange = {

        RenderDateRangePicker: function (this2, node) {
            var self = this2;
            var range_field = self.$timerange_qweb.find('.timerange_select_field').val();

            var timerange_is_datetime_field = self.timerange_fields[range_field] == 'datetime' ? true : false;
            var l10n = _t.database.parameters,
                datetime_format = time.getLangDatetimeFormat(),
                server_datetime_format = timerange_is_datetime_field ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD';

            self.timerange_domain = [];
            var renderer = self.renderer;
            var original_domain = renderer.original_domain || []

            self.update({
                'domain': original_domain
            }, undefined);

            self.$timerange_qweb.find('.timerange_time_field').css('width', timerange_is_datetime_field ? 225 : 150);
            self.$timerange_qweb.find('.timerange_time_field').daterangepicker({
                showDropdowns: true,
                timePicker: timerange_is_datetime_field,
                timePickerIncrement: 5,
                timePicker24Hour: true,
                startDate: moment().startOf('day'),
                endDate: moment().startOf('day'),
                locale: {
                    format: timerange_is_datetime_field ? datetime_format.substring(0, 16) : datetime_format.substring(0, 10),
                    applyLabel: _t('Apply'),
                    cancelLabel: _t('Cancel'),
                    customRangeLabel: _t('Custom Range'),
                },

                ranges: {
                    'Hoy': [moment().startOf('day'), moment().endOf('day')],
                    'Ayer': [moment().startOf('day').subtract(1, 'days'), moment().endOf('day').subtract(1, 'days')],
                    'Últimos 7 dias': [moment().startOf('day').subtract(6, 'days'), moment().endOf('day')],
                    'Últimos 30 dias': [moment().startOf('day').subtract(29, 'days'), moment().endOf('day')],
                    'Mes Actual': [moment().startOf('month'), moment().endOf('month')],
                    'Último Mes': [moment().subtract(1, 'month').startOf('month'), moment().subtract(1, 'month').endOf('month')]
                }
            });
            var timerange_time_field = self.$timerange_qweb.find('.timerange_time_field')
            timerange_time_field.val('');
            timerange_time_field.on('cancel.daterangepicker', function (ev, picker) {
                timerange_time_field.val('');
                self.timerange_domain = [];
                self.update({
                    'domain': original_domain
                }, undefined);
            });
            timerange_time_field.on('apply.daterangepicker', function (ev, picker) {
                var start = moment(picker.startDate),
                    end = moment(picker.endDate);
                if (self.timerange_fields[range_field] == 'datetime') {
                    start.subtract(session.getTZOffset(start.format(server_datetime_format)), 'minutes');
                    end.subtract(session.getTZOffset(end.format(server_datetime_format)), 'minutes');
                }
                // console.log(start.format(server_datetime_format), end.format(server_datetime_format))
                self.timerange_domain = [
                    '&',
                    [range_field, '>=', start.format(server_datetime_format)],
                    [range_field, '<=', end.format(server_datetime_format)]
                ]
                if (self.timerange_domain !== undefined && self.timerange_domain.length > 0) {
                    var domain = original_domain.concat(self.timerange_domain)

                    if (renderer.noContentHelp !== undefined) {
                        renderer.noContentHelp = false;
                    }
                    self.update({
                        'domain': domain
                    }, undefined);
                } else {
                    self.update({
                        'domain': original_domain
                    }, undefined);
                }
            });
            self.$timerange_qweb.appendTo(node);
        },

    }

    ListController.include({

        renderButtons: function () {
            var self = this;
            this._super.apply(this, arguments);

            self.timerange_fields = {};
            var timerange_fields = [],
                tmp_fields = {};

            _.each(self.initialState.fields, function (value, key, list) {
                if (value.store && value.type === "datetime" || value.type === "date") {
                    tmp_fields[key] = [value.type, value.string];
                }
            });

            _.each(self.initialState.fieldsInfo.list, function (value, key, list) {
                if (tmp_fields[key]) {
                    self.timerange_fields[key] = tmp_fields[key][0];
                    timerange_fields.push([key, value.string || tmp_fields[key][1]]);
                }
            });

            if (timerange_fields.length > 0) {
                self.$timerange_qweb = $(QWeb.render('timerange.SearchTimeRange', {
                    'timerange_fields': timerange_fields
                }))
                SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                self.$timerange_qweb.find('.timerange_select_field').on('change', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                })
                self.$timerange_qweb.find('.btn').on('click', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                })
            }
        },
        _onSearch: function (searchQuery) {
			this.renderer.original_domain = searchQuery.domain;
			if (searchQuery.domain != undefined && this.timerange_domain != undefined) {
				searchQuery.domain = searchQuery.domain.concat(this.timerange_domain)
			}
			return this._super(searchQuery);
		},

    });



    PivotController.include({

        renderButtons: function ($node) {
            var self = this;
            this.$timerange_node = $node;
            this._super.apply(this, arguments);

            self.timerange_fields = {};
            var timerange_fields = [];

            _.each(self.initialState.fields, function (value, key, list) {
                if (value.store && value.type === "datetime" || value.type === "date") {
                    self.timerange_fields[key] = value.type;
                    timerange_fields.push([key, value.string]);
                }
            });
            if (timerange_fields.length > 0) {
                self.$timerange_qweb = $(QWeb.render('timerange.SearchTimeRange', {
                    'timerange_fields': timerange_fields
                }))
                SearchTimeRange.RenderDateRangePicker(self, self.$buttons.find('.o_pivot_download').parent());
                self.$timerange_qweb.find('.timerange_select_field').on('change', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons.find('.o_pivot_download').parent());
                })
                self.$timerange_qweb.find('.btn').on('click', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons.find('.o_pivot_download').parent());
                })

            }
        },

        _onSearch: function (searchQuery) {
			this.renderer.original_domain = searchQuery.domain;
			if (searchQuery.domain != undefined && this.timerange_domain != undefined) {
				searchQuery.domain = searchQuery.domain.concat(this.timerange_domain)
			}
			return this._super(searchQuery);
		},


    });



    KanbanController.include({

        renderButtons: function ($node) {
            var self = this;
            this.$timerange_node = $node;
            this._super.apply(this, arguments);

            self.timerange_fields = {};
            var timerange_fields = [],
                tmp_fields = {};

            _.each(self.initialState.fields, function (value, key, list) {
                if (value.store && value.type === "datetime" || value.type === "date") {
                    tmp_fields[key] = [value.type, value.string];
                }
            });
            _.each(self.initialState.fieldsInfo.kanban, function (value, key, list) {
                if (tmp_fields[key]) {
                    self.timerange_fields[key] = tmp_fields[key][0];
                    timerange_fields.push([key, value.string || tmp_fields[key][1]]);
                }
            });

            if (timerange_fields.length > 0) {
                self.$timerange_qweb = $(QWeb.render('timerange.SearchTimeRange', {
                    'timerange_fields': timerange_fields
                }))
                SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                self.$timerange_qweb.find('.timerange_select_field').on('change', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                })
                self.$timerange_qweb.find('.btn').on('click', function () {
                    SearchTimeRange.RenderDateRangePicker(self, self.$buttons);
                })

            }
        },

        _onSearch: function (searchQuery) {
			this.renderer.original_domain = searchQuery.domain;
			if (searchQuery.domain != undefined && this.timerange_domain != undefined) {
				searchQuery.domain = searchQuery.domain.concat(this.timerange_domain)
			}
			return this._super(searchQuery);
		},


    });
});
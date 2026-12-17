/** live = calculated and checked · partial = provisional, awaiting validation · awaiting = no data source yet */
export type IndicatorStatus = 'live' | 'partial' | 'awaiting'

export interface Indicator { id: string, title: string, status?: IndicatorStatus }
export interface IndicatorArea { id: string, title: string, indicators: Indicator[] }

export const indicatorAreas: IndicatorArea[] = [
  {
    id: 'returns',
    title: 'Returns',
    indicators: [
      { id: 'total-returns', title: 'Total Returns' },
      { id: 'return-type-share', title: 'Return Share by Type' },
      { id: 'restocked-items', title: 'Restocked Items' },
      { id: 'outlet-items', title: 'Outlet Items' },
      { id: 'auction-items', title: 'Auction Items' },
      { id: 'blocked-materials', title: 'Blocked Materials' },
      { id: 'return-reasons', title: 'Return Reasons' },
    ],
  },
  {
    id: 'cancellations',
    title: 'Cancellations',
    indicators: [{ id: 'canceled-orders', title: 'Total Canceled Orders', status: 'live' }],
  },
  {
    id: 'inbound',
    title: 'Inbound',
    indicators: [
      { id: 'actual-vs-planned-inbound', title: 'Actual vs. Planned Receiving', status: 'partial' },
      { id: 'receiving-accuracy', title: 'Receiving Accuracy', status: 'awaiting' },
      { id: 'receiving-quality', title: 'Receiving Quality', status: 'awaiting' },
      { id: 'cost-per-unit-received', title: 'Cost per Unit Received', status: 'partial' },
      { id: 'receiving-schedule-compliance', title: 'Receiving Schedule Compliance', status: 'awaiting' },
      { id: 'import-pipeline', title: 'Import Pipeline', status: 'partial' },
      { id: 'in-transit-aging', title: 'Domestic In-Transit Aging', status: 'partial' },
    ],
  },
  {
    id: 'picking',
    title: 'Picking',
    indicators: [{ id: 'items-per-order', title: 'Items per Order' }],
  },
  {
    id: 'warehousing',
    title: 'Warehousing',
    indicators: [
      { id: 'warehousing-totals', title: 'Warehousing Totals' },
      { id: 'aging-fifo', title: 'Aging (FIFO)' },
    ],
  },
  {
    id: 'general',
    title: 'General',
    indicators: [
      { id: 'service-level', title: 'Service Level' },
      { id: 'total-lead-time', title: 'Total Lead Time' },
    ],
  },
  {
    id: 'costs',
    title: 'Costs',
    indicators: [
      { id: 'warehouse-cost-to-sales', title: 'Warehouse Cost as a Share of Sales' },
      { id: 'logistics-cost-per-unit', title: 'Logistics Cost per Unit' },
    ],
  },
  {
    id: 'inventory',
    title: 'Inventory',
    indicators: [
      { id: 'inventory-accuracy', title: 'Inventory Accuracy' },
      { id: 'inventory-losses', title: 'Inventory Losses' },
      { id: 'inventory-adjustment-rate', title: 'Inventory Adjustment Rate' },
      { id: 'stock-coverage', title: 'Stock Coverage' },
      { id: 'inventory-count-frequency', title: 'Inventory Count Frequency' },
    ],
  },
  {
    id: 'data',
    title: 'Data',
    indicators: [{ id: 'data-sources', title: 'Data Sources & Method', status: 'live' }],
  },
]
